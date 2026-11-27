"""Локальная веб-версия журнала учебного боя."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .__main__ import COMBAT_ACTIONS
from .demo import simulate_combat


def render(seed):
    world, decisions = simulate_combat(seed)
    rows = []
    for step in decisions:
        actor = "Герой" if step["actor_id"] == "hero" else "Противник"
        rows.append(f'<tr><td>{step["round"]}</td><td>{actor}</td><td>{step["hp"]}</td>'
                    f'<td>{COMBAT_ACTIONS[step["action_id"]]}</td></tr>')
    outcome = "Бой продолжается" if world.combat else "Бой завершён"
    for event in world.events:
        if event.kind == "victory":
            outcome = f'Победа · +{event.details["xp"]} опыта'
        elif event.kind == "defeat":
            outcome = "Поражение · возвращение в храм"
        elif event.kind == "round_resolved" and event.details["escaped"]:
            outcome = "Побег · бой завершён"
    return f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Герой на удалёнке · Учебный бой</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#faf2df;color:#34291f;font:17px/1.5 system-ui}}
main{{max-width:760px;margin:5vh auto;padding:24px}}h1{{font: bold clamp(34px,6vw,60px) Georgia,serif;margin:.2em 0}}
header{{border-bottom:3px solid #604e37;padding-bottom:20px}}h2{{font: bold 26px Georgia,serif}}
table{{width:100%;border-collapse:collapse}}td,th{{text-align:left;padding:9px 4px;border-bottom:1px solid #ccbea4}}
input,button{{font:inherit;border:1px solid #74634c;padding:6px 10px;border-radius:5px}}
button{{background:#185d54;color:white;cursor:pointer}} input{{width:8em}}form{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
</style><main><header><h1>Герой на удалёнке</h1><form>
<label for="seed">Seed мира</label><input id="seed" name="seed" type="number" required value="{seed}">
<button>Провести бой</button></form></header><h2>Учебный бой</h2>
<table><thead><tr><th>Раунд</th><th>Участник</th><th>HP</th><th>Действие</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table><h2>{outcome}</h2>
<p>Здоровье героя после боя — {world.hero.hp} из {world.hero.max_hp}.</p></main></html>"""


class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/":
            self.send_error(404)
            return
        try:
            seed = int(parse_qs(url.query).get("seed", ["42"])[0])
        except ValueError:
            self.send_error(400, "Invalid seed")
            return
        page = render(seed).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8765), Preview).serve_forever()
