"""One outdoor world, cast and scheduler for independent player characters."""

from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import combinations, islice
from math import dist
from types import SimpleNamespace

from .activities import hero_activity
from .campaign_map import ARRIVALS, SURFACE_PLACES, TAVERN_FLOORS, UNDERGROUND, visible_path
from .decisions import decision_options, prior_scores
from .flavor import SHARED_GREETINGS
from .hero_tactics import remember_resource, resource_benefit
from .progression import CLASSES
from .solo_adventures import _standing_slots, standing_position
from .terrain import ENCOUNTERS

SOCIAL_DISTANCE = 6
SOCIAL_INTERVAL_TICKS = 240
GREETING_INTERVAL_TICKS = 160
GREETING_PAIR_INTERVAL_TICKS = 960
EXPEDITION_LIMIT_TICKS = 360


def public_actor(owner):
    return "traveler-" + sha256(f"world-avatar:{owner}".encode()).hexdigest()[:24]


@dataclass(frozen=True)
class Expedition:
    leader: str
    follower: str
    started: int
    origin: str
    leader_receipt: tuple | None = None
    follower_receipt: tuple | None = None
    participated: bool = False

    @property
    def id(self):
        return f"expedition:{self.leader}:{self.follower}:{self.started}"


class SharedWorld:
    """Owns the outdoor phase, cast and cross-owner updates under SessionStore's lock."""

    def __init__(self, *, arena_pair_heroes=True):
        self.players = {}
        self.sleeping = {}
        self.host = None
        self.phase = SimpleNamespace(tick=0)
        self.roster_seed = None
        self.expeditions = {}
        self.support = {}
        self._previous_contacts = {}
        self._last_greetings = {}
        self._last_pair_greetings = {}
        self._greeted_pairs = set()
        self._restored_rosters = {}
        self.visitor_positions = {}
        self.arena_pair_heroes = arena_pair_heroes

    @staticmethod
    def compatible(campaign):
        from .campaign import Campaign

        return isinstance(campaign, Campaign)

    def attach(self, owner, session, *, saved=None):
        campaign = session.campaign
        if not self.compatible(campaign):
            return
        actor = public_actor(owner)
        old_host = self.host if not self.players else None
        self.sleeping.pop(actor, None)
        self.players[actor] = session
        campaign.shared_world, campaign.shared_actor_id = self, actor
        if match := campaign.arena_duel:
            peers = (self.players.get(participant) for participant in match.players if participant != actor)
            for peer in peers:
                if peer and peer.campaign.arena_duel and peer.campaign.arena_duel.id == match.id:
                    shared = max((match, peer.campaign.arena_duel), key=lambda active: (len(active.rounds), active.phase == "fight"))
                    peer.campaign.arena_duel = campaign.arena_duel = shared
        self.phase.tick = max(self.phase.tick, (saved or {}).get("tick", campaign.world.tick))
        if self.host is None or saved and saved.get("roster"):
            self.host = campaign
            self.roster_seed = (saved or {}).get("roster_seed", campaign.seed)
            self.visitor_positions = {actor: (site, tuple(point)) for actor, (site, point)
                                      in (saved or {}).get("visitor_positions", {}).items()}
        if saved and isinstance(record := saved.get("expedition"), dict):
            try:
                expedition = Expedition(**record)
            except (TypeError, ValueError):
                pass
            else:
                if expedition.leader == actor:
                    self.expeditions[actor] = expedition
        if saved is None:
            self._restored_rosters[actor] = campaign.party.copy()
        if old_host is not None and self.host is old_host and old_host is not campaign:
            self.bind()
            campaign.beacon_stage = old_host.beacon_stage
            campaign.honor_board = old_host.honor_board
            self.host = campaign
            campaign.world.phase_clock = self.phase
            session.dirty = True
            if old_host.shared_actor_id in self.sleeping:
                self.sleeping[old_host.shared_actor_id].dirty = True

    def bind(self):
        from .campaign import ADVENTURERS, NPCS

        if self.host is None:
            return
        host = self.host
        for actor, session in self.players.items():
            campaign = session.campaign
            if campaign is not host:
                campaign.adventurer_stock = host.adventurer_stock
                campaign.solo_worlds = host.solo_worlds
                campaign.npc_jobs = host.npc_jobs
                campaign.npc_life = host.npc_life
                campaign.conversations = host.conversations
                campaign.market_auction = host.market_auction
                campaign.npc_injuries = host.npc_injuries
                campaign.surface_claims = host.surface_claims
                for member in (*NPCS, *ADVENTURERS):
                    campaign.minds[member] = host.minds[member]
            campaign.world.phase_clock = self.phase
            campaign._refresh_equipment_rules()
        self.bind_solos()
        self._bind_learning()
        if self._restored_rosters:
            # Legacy saves may each have hired a copy of the same adventurer.
            hired = set()
            for session in sorted(self.players.values(), key=lambda item: item.campaign is not host):
                campaign = session.campaign
                campaign.party[:] = [actor for actor in campaign.party if actor not in hired]
                hired.update(campaign.party)
            self._restored_rosters.clear()
        for location, claim in tuple(host.surface_claims.items()):
            if claim.get("actor") == "hero":
                host.surface_claims[location] = {**claim, "actor": host.shared_actor_id}
        for expedition in tuple(self.expeditions.values()):
            if not {expedition.leader, expedition.follower} <= self.players.keys():
                self.end(expedition)
        for actor, session in self.players.items():
            for episode in session.campaign.minds["hero"].recent:
                event_id = episode.event_id
                if not isinstance(event_id, str) or not event_id.startswith("shared-meeting:"):
                    continue
                fields = event_id.split(":", 3)
                if len(fields) != 4:
                    continue
                _, left, right, tick = fields
                if tick.isdecimal() and actor in (left, right):
                    key = (left, right)
                    self._previous_contacts[key] = max(self._previous_contacts.get(key, 0), int(tick))
                    self._last_greetings[actor] = max(self._last_greetings.get(actor, 0), int(tick))
                    self._last_pair_greetings[key] = max(self._last_pair_greetings.get(key, 0), int(tick))

    def bind_solos(self):
        host = self.host
        for member, solo in host.solo_worlds.items():
            solo._surface_host = host
            solo._surface_actor = solo.shared_actor_id = member
            solo.shared_world = self
            solo.world.phase_clock = self.phase
            solo._refresh_equipment_rules()

    def _bind_learning(self):
        if self.host is None:
            return
        from .campaign import ADVENTURERS

        for member in ADVENTURERS:
            state = self.host.learning.for_actor(member)
            if state.seed != self.roster_seed and not state.rows and state.model is None:
                state.seed = self.roster_seed
            for session in self.players.values():
                session.campaign.learning.characters[member] = state

    def ordered(self):
        return sorted(self.players.values(), key=lambda session: (
            self.following(session.campaign) is not None, session.campaign is not self.host,
            session.campaign.shared_actor_id))

    def is_host(self, campaign):
        return self.host is campaign

    def detach(self, owner, *, sleeping=False):
        actor = public_actor(owner)
        session = self.players.pop(actor, None)
        if session is None:
            if not sleeping:
                self.sleeping.pop(actor, None)
            return None
        campaign = session.campaign
        if self.host is campaign:
            self.host = next((row.campaign for row in self.players.values()), campaign if sleeping else None)
            if self.host:
                self.host.beacon_stage = campaign.beacon_stage
                self.host.honor_board = campaign.honor_board
        if self.host:
            for item in self.players.values():
                item.dirty = True
            for site, claim in tuple(self.host.surface_claims.items()):
                if claim.get("actor") == actor:
                    if generation := claim.get("generation"):
                        self.host.surface_claims[site] = {"respawn": self.phase.tick, "generation": generation}
                    else:
                        self.host.surface_claims.pop(site)
            for member in campaign.party:
                solo = self.host.solo_worlds.get(member)
                if solo:
                    solo.location = campaign.location if campaign.location in SURFACE_PLACES else "guild_board"
                    solo.travel = solo.pastime = None
                    self.host.adventurer_stock[member]["return_to_board"] = True
            self.bind()
        for key, expedition in tuple(self.expeditions.items()):
            if actor in (expedition.leader, expedition.follower):
                self.end(expedition)
        if sleeping:
            self.sleeping[actor] = session
        return self.host

    def hired_by(self, member):
        return next((session.campaign for session in self.players.values() if member in session.campaign.party), None)

    def mind(self, actor):
        if session := self.players.get(actor):
            return session.campaign.minds["hero"]
        if self.host is None:
            return None
        solo = self.host.solo_worlds.get(actor)
        return solo.minds["hero"] if solo else self.host.minds.get(actor)

    def presence(self, actor):
        from .campaign import ADVENTURERS, NPCS

        if session := self.players.get(actor):
            return self._stationary(session.campaign)
        if self.host is None:
            return None
        if actor in ADVENTURERS:
            if self.host._arena_reserved(actor):
                return None
            if leader := self.hired_by(actor):
                solo = self.host.solo_worlds.get(actor)
                return self._stationary(leader) if solo is None or solo.world.hero.hp > 0 else None
            if solo := self.host.solo_worlds.get(actor):
                return self._stationary(solo)
            return "guild_board", ADVENTURERS[actor].position
        if actor in NPCS:
            _, workplace, home = NPCS[actor]
            if location := self.host._npc_location(actor, workplace, home):
                return location, ARRIVALS[location]
        return None

    @staticmethod
    def _stationary(campaign):
        if (campaign.travel or campaign.ambush or campaign.world.combat or campaign.world.recovery_end_tick
                or campaign.world.hero.hp <= 0 or campaign.arena_duel):
            return None
        location = campaign.location
        point = ARRIVALS.get(location)
        return (location, point) if point is not None else None

    def can_meet(self, campaign, actor, distance=None):
        own = self._stationary(campaign)
        other = self.presence(actor)
        if not own or not other or own[0] != other[0]:
            return False
        if own[0] == "tavern_upper" and actor in self.players:
            return False
        if own[0] in UNDERGROUND:
            return self.hired_by(actor) is campaign
        return dist(own[1], other[1]) <= (SOCIAL_DISTANCE if distance is None else distance)

    def eligible_pair(self, left, right):
        return (left.shared_actor_id != right.shared_actor_id and not self.following(left)
                and not self.following(right) and left.shared_actor_id not in self.expeditions
                and right.shared_actor_id not in self.expeditions and self.can_meet(left, right.shared_actor_id))

    def witness_sign(self, campaign, event, helpful):
        from .campaign import ADVENTURERS

        deity = f"god:{campaign.god_id}"
        source = campaign.shared_actor_id
        outcome = "divine_help_witnessed" if helpful else "divine_harm_witnessed"
        for actor in (*self.players, *ADVENTURERS):
            if actor != source and self.can_meet(campaign, actor):
                self.mind(actor).remember(f"sign:{source}:{event.seq}", outcome,
                                          (deity, campaign.location), important=True)

    def _god_weeks(self, campaign):
        session = self.players.get(campaign.shared_actor_id)
        if session and session.god and campaign.world.event_clock:
            return session.god.public(campaign.world.event_clock())["age_seconds"] // (7 * 86400)
        return 0

    def _memory(self, campaign, partner, key, outcome, *, change=1, important=False):
        actor = campaign.shared_actor_id
        memory = getattr(campaign, "_remember_exchange", None)
        if memory is not None:
            return memory(actor, partner, key, outcome, (campaign.location,), change=change, important=important)
        own, other = self.mind(actor), self.mind(partner)
        own.remember(key, outcome, (campaign.location, partner), relations={partner: change}, important=important)
        other.remember(key, outcome, (campaign.location, actor), relations={actor: change}, important=important)

    def _interaction(self, left, right):
        actor, partner = left.shared_actor_id, right.shared_actor_id
        key = (actor, partner)
        if self.phase.tick - self._previous_contacts.get(key, -SOCIAL_INTERVAL_TICKS) < SOCIAL_INTERVAL_TICKS:
            return
        self._previous_contacts[key] = self.phase.tick
        pair_tick = self._last_pair_greetings.get(key, -GREETING_PAIR_INTERVAL_TICKS)
        if (key not in self._greeted_pairs and self.phase.tick - pair_tick >= GREETING_PAIR_INTERVAL_TICKS and all(
            self.phase.tick - self._last_greetings.get(member, -GREETING_INTERVAL_TICKS) >= GREETING_INTERVAL_TICKS
            for member in key
        )):
            self._greet(left, right, key)
        if left.location in ENCOUNTERS:
            self.invite(left, right)
        elif left.location == "guild_board":
            for leader, follower in ((left, right), (right, left)):
                contract = leader.quest
                if contract and contract.status == "accepted" and contract.template in ENCOUNTERS:
                    self.invite(leader, follower)
                    break

    def _greet(self, left, right, key):
        actor, partner = key
        encounter = f"shared-meeting:{actor}:{partner}:{self.phase.tick}"
        responses = [self._social_reply(party, peer, encounter) for party, peer in ((left, right), (right, left))]
        completed = all(agreed for agreed, _ in responses)
        if completed:
            self._memory(left, partner, encounter, "shared_meeting", important=True)
            self._greeted_pairs.add(key)
            self._last_greetings.update(dict.fromkeys(key, self.phase.tick))
            self._last_pair_greetings[key] = self.phase.tick
            recent = set()
            for campaign in (left, right):
                lines = (event.details["speech"]["line"] for event in reversed(campaign.world.events[-60:])
                         if event.kind == "shared_meeting")
                for previous in islice(lines, 3):
                    recent.add(previous.split(". ", 1)[1] if previous.startswith("Почтение богу по имени ") else previous)
            options = [exchange for exchange in SHARED_GREETINGS if recent.isdisjoint(exchange)]
            choice = int.from_bytes(sha256(encounter.encode()).digest()[:4], "big")
            greeting = options[choice % len(options)]
        else:
            greeting = ("", "")
        for (participant, other), (_, receipt), line in zip(((left, right), (right, left)), responses, greeting, strict=True):
            participant._learning_settle(receipt, extra={"social": float(completed),
                                                         "relationship_delta": int(completed)})
            self.players[participant.shared_actor_id].dirty = True
            if completed:
                peer_name = self.players[other.shared_actor_id].name
                if participant.god_name and self._god_weeks(participant) >= 4:
                    line = f"Почтение богу по имени {participant.god_name}. {line}"
                speech = {"npc": other.shared_actor_id, "speaker": peer_name, "location": left.location, "line": line}
                event = participant.world.record("shared_meeting", "hero", interaction=encounter,
                                                 partner=other.shared_actor_id, companion=peer_name,
                                                 location=left.location, speech=speech)
                if participant is left:
                    participant._thread_for_event(event, speech)
                    thread_id = event.details["_thread"]
                else:
                    event.details["_thread"] = thread_id
                    thread = self.host.conversations[thread_id]
                    turn_id = f"{partner}:{event.seq}"
                    event.details["_thread_turn"] = turn_id
                    thread.add(turn_id, actor, peer_name, speech["line"], event.kind)

    def _social_reply(self, campaign, peer, encounter):
        subject = peer.shared_actor_id
        observation = campaign._observation(
            "hero", "social_reply", "greet_traveler", {"interlocutor": subject, "visitor": subject},
            ("accept_chat", "decline_chat"), (subject, campaign.location),
        )
        regard = observation.relationships.get(subject, 50)
        scores = {"accept_chat": 40 + regard / 2 + observation.outlook.sociability / 5, "decline_chat": 57}
        prior = max(decision_options(observation), key=lambda option: scores[option.action_id])
        choice, source, receipt = campaign._learning_choose(observation, prior, scores, episode_id=encounter,
                                                             policy_kind="social")
        if source:
            campaign._record_choice("hero", observation.situation, choice, source)
        return choice.action_id == "accept_chat", receipt

    def interact(self):
        if self.host:
            self.host._advance_season()
            self.host._advance_npc_life()
            self.host._advance_market_auction()
        nearby = set()
        for left, right in combinations(sorted(self.players), 2):
            left_campaign, right_campaign = self.players[left].campaign, self.players[right].campaign
            if self.eligible_pair(left_campaign, right_campaign):
                nearby.add((left, right))
                self._interaction(left_campaign, right_campaign)
        self._greeted_pairs.intersection_update(nearby)
        for actor in tuple(self.support):
            if actor not in self.expeditions:
                self.support.pop(actor)

    def following(self, campaign):
        actor = campaign.shared_actor_id
        return next((group for group in self.expeditions.values() if group.follower == actor), None)

    def invite(self, leader, follower):
        actor, partner = leader.shared_actor_id, follower.shared_actor_id
        surface_start = leader.location in SURFACE_PLACES or leader.location == "guild_board"
        if (not self.eligible_pair(leader, follower) or not surface_start
                or follower.party or leader.world.night_ticks_left or not self._ready_for_expedition(leader)
                or not self._ready_for_expedition(follower)):
            return False
        prospective = Expedition(actor, partner, self.phase.tick, leader.location)
        consent = [self._consent(candidate, counterpart, prospective.id)
                   for candidate, counterpart in ((leader, follower), (follower, leader))]
        if not all(accepted for accepted, _ in consent):
            for participant, (_, receipt) in zip((leader, follower), consent, strict=True):
                participant._learning_settle(receipt, extra={"social": 0})
            return False
        expedition = replace(prospective, leader_receipt=consent[0][1], follower_receipt=consent[1][1])
        self.expeditions[actor] = expedition
        self._memory(leader, partner, expedition.id, "joint_expedition_started", important=True)
        self._record_expedition(expedition, "shared_expedition_started")
        return True

    @staticmethod
    def _ready_for_expedition(campaign):
        hero = campaign.world.hero
        return not campaign.retreating and hero.hp * 4 >= hero.max_hp * 3

    def _consent(self, campaign, peer, episode_id):
        hero, friend = campaign.world.hero, peer.world.hero
        subject = peer.shared_actor_id
        facts = {"visitor": subject, "target": campaign.location, "hp": hero.hp, "max_hp": hero.max_hp,
                 "gold": hero.gold, "level": hero.level, "hero_level": friend.level, "hero_hp": friend.hp,
                 "hero_max_hp": friend.max_hp, "hire_fee": 0, "party_size": 2,
                 "own_supplies": hero.potions, "hero_supplies": friend.potions}
        if peer.god_id:
            facts["god_regard"] = campaign.minds["hero"].god_regard(f"god:{peer.god_id}")
        observation = campaign._observation("hero", "join_party", "join_shared_expedition", facts,
                                            ("join_party", "decline_party"), (subject, campaign.location))
        prior = campaign.decide(observation)
        if prior not in decision_options(observation):
            return False, None
        choice, source, row_id = campaign._learning_choose(observation, prior, episode_id=episode_id, policy_kind="social")
        campaign._record_choice("hero", "join_party", choice, source or "provider")
        self.players[campaign.shared_actor_id].dirty = True
        return choice.action_id == "join_party", row_id

    def _record_expedition(self, expedition, kind, **details):
        for actor, partner in ((expedition.leader, expedition.follower), (expedition.follower, expedition.leader)):
            session = self.players.get(actor)
            peer = self.players.get(partner)
            if session is not None and peer is not None:
                session.campaign.world.record(kind, "hero", interaction=expedition.id, partner=partner,
                                              companion=peer.name, location=session.campaign.location, **details)
                session.dirty = True

    def end(self, expedition, outcome=None):
        self.expeditions.pop(expedition.leader, None)
        if (pending := self.support.pop(expedition.leader, None)) and (follower := self.players.get(expedition.follower)):
            follower.campaign._learning_discard(pending[0])
        receipts = ((expedition.leader, expedition.leader_receipt),
                    (expedition.follower, expedition.follower_receipt))
        for actor, receipt in receipts:
            if session := self.players.get(actor):
                campaign = session.campaign
                result = 1. if outcome == "victory" else -.5 if outcome == "defeat" else 0.
                campaign._learning_settle(receipt, defeat=outcome == "defeat", extra={"social": result})
                session.dirty = True
                fight = campaign.world.combat
                if fight and expedition.follower in fight.companions:
                    fight.companions = tuple(member for member in fight.companions if member != expedition.follower)
                    fight.assistance.pop(expedition.follower, None)
        if outcome is None:
            self._record_expedition(expedition, "shared_expedition_ended")

    def follow(self, campaign, now, expedition):
        session = self.players.get(expedition.leader)
        leader = session.campaign if session else None
        if (not leader or self.phase.tick - expedition.started >= EXPEDITION_LIMIT_TICKS
                or leader.location in UNDERGROUND or leader.world.recovery_end_tick or campaign.world.recovery_end_tick
                or leader.travel and leader.travel.destination in UNDERGROUND
                or leader.retreating and not leader.world.combat):
            self.end(expedition)
            return False
        campaign.world.advance(now)
        campaign.location = leader.location
        offset = campaign.world.tick - leader.world.tick
        if leader.travel:
            trip = leader.travel
            campaign.travel = replace(trip, start_tick=trip.start_tick + offset, end_tick=trip.end_tick + offset)
        else:
            campaign.travel = None
        return True

    def prepare_support(self, leader):
        expedition = self.expeditions.get(leader.shared_actor_id)
        if not expedition:
            return
        follower = self.players[expedition.follower].campaign
        actor = follower.world.hero
        fight = leader.world.combat
        if (leader.location in UNDERGROUND or follower.location != leader.location or follower.travel
                or actor.hp <= 0 or follower.world.recovery_end_tick or leader.world.actors[fight.enemy_id].kind == "training"):
            return
        if expedition.follower in fight.assistance:
            return
        if pending := self.support.pop(expedition.leader, None):
            follower._learning_discard(pending[0])
        facts = leader.world.combat_facts("hero")
        resource = leader.world.combat_resource(actor, member=expedition.follower)
        enemy = leader.world.actors[fight.enemy_id]
        can_finish = enemy.hp <= leader.world.attack_damage(leader.world.hero, enemy, "attack") + 3
        facts.update(own_health=actor.hp, own_max_health=actor.max_hp, visitor=expedition.leader,
                     role="healer" if actor.specialization == "class_healer" else "damage", resource=resource,
                     can_finish=can_finish, elite_skill=leader.world.elite_skill())
        options = ("assist_guard", "assist_attack")
        if (actor.specialization == "class_healer" and leader.world.hero.hp < leader.world.hero.max_hp
                and leader.world.can_restore_health(leader.world.hero)):
            options += ("assist_heal",)
        costs = leader.world.support_costs(expedition.follower, actor, options)
        facts["resource_costs"] = costs
        if resource:
            options = tuple(action for action in options if costs.get(action, 0) <= resource["current"])
        observation = follower._observation("hero", "party_combat", "protect_party", facts, options,
                                            (expedition.leader, leader.location, facts["enemy_kind"]))
        prior = follower.decide(observation)
        choice, source, row_id = follower._learning_choose(observation, prior, prior_scores(observation),
                                                            episode_id=expedition.id, policy_kind="combat")
        follower._record_choice("hero", "party_combat", choice, source or "provider")
        if expedition.follower not in fight.companions:
            fight.companions = (*fight.companions, expedition.follower)
        if actor.specialization in ("class_mage", "class_healer") and expedition.follower not in fight.rear_line:
            fight.rear_line.append(expedition.follower)
        lessons = follower.minds["hero"].combat_lessons.get(facts["enemy_kind"], ())
        action = leader.world.set_support_spell(expedition.follower, actor, choice.action_id, lessons=lessons)
        fight.assistance[expedition.follower] = action
        self.support[expedition.leader] = (row_id, action)

    def apply_round(self, leader, event):
        actor = leader.shared_actor_id
        expedition = self.expeditions.get(actor)
        pending = self.support.pop(actor, None)
        if not expedition or pending is None:
            return
        follower = self.players[expedition.follower].campaign
        details = event.details
        row_id, action = pending
        if details["assistance"].get(expedition.follower) != action:
            follower._learning_discard(row_id)
            return
        if not expedition.participated and not details["escaped"]:
            expedition = replace(expedition, participated=True)
            self.expeditions[actor] = expedition
        damage = details.get("companion_damage", {}).get(expedition.follower, 0)
        if damage:
            follower.world.hero.hp = max(0, follower.world.hero.hp - damage)
            follower._wear_gear("defend", {"hero": damage})
            if follower.world.hero.hp == 0:
                from .world import RECOVERY_DESTINATION, RECOVERY_TICKS

                follower.location = RECOVERY_DESTINATION
                follower.world.recovery_end_tick = follower.world.tick + RECOVERY_TICKS
        contribution = 0
        spent = details.get("resources_spent", {}).get(expedition.follower, 0)
        extra = {"resource_spent": spent} if spent else {}
        if action in {"assist_attack", "assist_spell"} and not details["escaped"]:
            attack = {"attack", "strike", "magic", "assist_attack", "assist_spell", "assist_shoot", "assist_hunt"}
            hits = (details["choices"]["hero"], *details["assistance"].values())
            enemy = next(actor for actor in details["choices"] if actor != "hero")
            contribution = details["damage"].get(enemy, 0) / max(1, sum(action in attack for action in hits))
            extra["damage_dealt"] = contribution
        elif action in {"assist_guard", "assist_heal"}:
            field = "party_guard" if action == "assist_guard" else "party_healing"
            target = "ally_damage_prevented" if action == "assist_guard" else "ally_healing"
            contribution = details.get(field, 0) / sum(assist == action for assist in details["assistance"].values())
            extra[target] = contribution
        follower._learning_settle(row_id, defeat=follower.world.hero.hp == 0, extra=extra)
        support_event = follower.world.record("shared_expedition_round", "hero", interaction=expedition.id,
                                              partner=expedition.leader, action=action, damage=damage,
                                              contribution=contribution, resource_spent=spent)
        foe = details["enemy_id"]
        kind = foe.split("-", 1)[0]
        remember_resource(follower.minds["hero"], f"resource:{support_event.seq}", kind, action, spent,
                          resource_benefit(details, expedition.follower, foe))
        if action == "assist_heal" and contribution:
            follower._learn_skill(support_event, "first_aid", (leader.location,), success=True)

    def outcome(self, leader, event, outcome):
        expedition = self.expeditions.get(leader.shared_actor_id)
        if not expedition or expedition.follower not in self.players:
            return
        if not expedition.participated:
            self.end(expedition)
            return
        partner = expedition.follower
        change = 5 if outcome == "victory" else -2 if outcome == "defeat" else 0
        memory_id = f"{expedition.id}:{event.kind}:{event.seq}"
        own = self.mind(expedition.leader)
        other = self.mind(partner)
        own.remember(memory_id, f"joint_{outcome}", (partner, expedition.origin),
                     relations={partner: change}, important=True)
        other.remember(memory_id, outcome, (expedition.leader, expedition.origin),
                       relations={expedition.leader: change}, important=True)
        self._record_expedition(expedition, "shared_expedition_outcome", outcome=outcome)
        self.end(expedition, outcome)

    def credit(self, actor, share, source):
        if session := self.players.get(actor):
            world = session.campaign.world
            share["xp"] = world.award_xp(share["xp"])
            world.change_gold(share["gold"], source)
            session.dirty = True
            return True
        return False

    def expedition_snapshot(self, campaign):
        actor = campaign.shared_actor_id
        expedition = self.expeditions.get(actor) or self.following(campaign)
        return ({"id": expedition.id, "leader": expedition.leader, "follower": expedition.follower,
                 "started": expedition.started, "origin": expedition.origin} if expedition else None)

    @staticmethod
    def _can_see_outing(viewer, peer):
        if (viewer.arena_duel and viewer._arena_arrived()) or (peer.arena_duel and peer._arena_arrived()):
            return False
        if viewer.location in UNDERGROUND or peer.location in UNDERGROUND:
            return False
        if "tavern_upper" in (viewer.location, peer.location):
            return viewer.location in TAVERN_FLOORS and peer.location in TAVERN_FLOORS
        if peer.travel and peer.travel.destination in UNDERGROUND:
            return False
        if peer.location == viewer.location:
            return True
        return (peer.location in SURFACE_PLACES and viewer.location in SURFACE_PLACES
                and dist(ARRIVALS[viewer.location], ARRIVALS[peer.location]) <= 35)

    def _outing_projection(self, viewer, peer):
        offset = viewer.world.tick - peer.world.tick
        trip = peer._travel_snapshot(peer.travel)
        position = ARRIVALS[peer.location]
        searching = bool(peer.arena_duel and not peer._arena_arrived())
        if searching and (origin := peer.arena_charge.get("origin")) and (leg := origin["travel"]):
            distance = sum(dist(a, b) for a, b in zip(leg["path"], leg["path"][1:]))
            elapsed = max(0, origin["tick"] - leg["start_tick"])
            progress = min(1, elapsed / max(1, leg["end_tick"] - leg["start_tick"]))
            if distance:
                position = visible_path(leg["path"], distance * progress)[-1]
        if trip:
            trip["start_tick"] += offset
            trip["end_tick"] += offset
        return {"location": peer.location, "position": position, "rest_bed": peer._sleeping_bed(),
                "hospital_bed": peer.hospital_bed if peer._recovering_at_hospital() else None,
                "tick": viewer.world.tick, "travel": trip, "completed": [],
                "fighting": bool(peer.world.combat or self.following(peer)), "arena_searching": searching}

    def hired_outing(self, viewer, leader, member):
        from .campaign import ADVENTURERS

        if self._can_see_outing(viewer, leader):
            outing = self._outing_projection(viewer, leader)
            if not outing["travel"] and not outing["fighting"]:
                outing["standing_position"] = standing_position(leader.location, member, tuple(ADVENTURERS))
            return outing
        return {"location": viewer.location, "position": None, "tick": viewer.world.tick}

    def place_visitors(self, campaign, snapshot):
        """Keep a visitor's standing position until they leave the stop."""
        from .campaign import ADVENTURERS

        visitors = {}
        fixed = {}

        def add(actor, visitor):
            if self._stationary(visitor) and not visitor._chest_visit():
                visitors[actor] = visitor.location

        for actor, session in self.players.items():
            add(actor, session.campaign)
        for actor in ADVENTURERS:
            if self.host._arena_reserved(actor):
                continue
            if leader := self.hired_by(actor):
                add(actor, leader)
                continue
            if solo := self.host.solo_worlds.get(actor):
                add(actor, solo)
            else:
                fixed[actor] = ADVENTURERS[actor].position
        for npc in snapshot["npcs"] + snapshot["extras"]:
            if npc["location"] and not npc["transition"] and npc["routine"] not in {
                "work", "sleep", "meal", "tavern", "recover",
            }:
                visitors[npc["id"]] = npc["location"]

        positions = {actor: (site, point) for actor, (site, point) in self.visitor_positions.items()
                     if visitors.get(actor) == site and all(dist(point, other) >= 1.05 for other in fixed.values())}
        occupied = {*fixed.values(), *(point for _, point in positions.values())}
        for actor, site in sorted(visitors.items()):
            if actor in positions:
                continue
            for point in _standing_slots(site, 25):
                if all(dist(point, other) >= 1.05 for other in occupied):
                    positions[actor] = site, point
                    occupied.add(point)
                    break
        self.visitor_positions = positions

        def at(actor):
            return positions[actor][1] if actor in positions else fixed.get(actor)

        snapshot["standing_position"] = at(campaign.shared_actor_id)
        for npc in snapshot["npcs"] + snapshot["extras"]:
            if point := at(npc["id"]):
                npc["standing_position"] = point
        for actor in snapshot["guild_adventurers"] + snapshot["shared_actors"]:
            outing = actor.get("outing")
            if outing and outing.get("position") and not outing.get("travel") and not outing.get("fighting"):
                outing["standing_position"] = at(actor["id"])

    def public_presence(self, campaign):
        """Public snapshot fields. Guest identities and private save data stay private."""
        actors = []
        for actor, session in sorted(self.players.items()):
            peer = session.campaign
            if peer is campaign or not self._can_see_outing(campaign, peer):
                continue
            hero = peer.world.hero
            profile = CLASSES.get(hero.specialization)
            actors.append({"id": actor, "name": session.name, "gender": session.gender,
                           "god_name": peer.god_name, "god_disposition": peer.world.sign_disposition(),
                           "god_age_seconds": session.god.public(campaign.world.event_clock())["age_seconds"]
                           if session.god and campaign.world.event_clock else None,
                           "level": hero.level, "class": profile.name if profile else None,
                           "intoxication": peer.world.intoxication,
                           "activity": hero_activity(peer),
                           "class_icon": profile.icon if profile else None,
                           "equipment": peer.equipment.copy(), "equipment_details": peer._equipped_details(),
                           "appearance": peer.appearance.copy(), "outing": self._outing_projection(campaign, peer)})
        return actors
