# Market auction

## ADDED Requirements

### Requirement: General bidding
The auction in the Market Court SHALL be a general auction on the surface: lots from hero, adventurers and traders, sessions every game hour during the day, up to three lots per session, at night, the auction is closed, each lot should be sold to the buyer with the highest price limit among no more than three people.

#### Scenario: Session by day
- **WHEN** it's the game hour in the afternoon and there are lots at the auction.
- **THEN** the auctioneer opens the session and sells up to three lots, and the public gathers in the square.

#### Scenario: Night
- **WHEN** nightfall
- **THEN** new lots and bets are not available, and existing lots are saved until the morning

### Requirement: Outcome and Commission
A sold lot SHALL go to its buyer. The seller SHALL receive the price less 10%. An unsold lot SHALL return to its owner. The auction SHALL NOT create or destroy items or gold.

#### Scenario: Sold with a premium
- **WHEN** hero surrendered the trophy for 2 gold and buyers raised the price to 5
- **THEN** hero gets 4 gold (5 minus commission), buyer - trophy, commission is accounted for

#### Scenario: No buyers
- **WHEN** no one wanted to go to the lot.
- **THEN** the lot is returned to the owner by the same object

### Requirement: What is sold and what is bought
The hero SHALL be able to auction trophies and stocks. The adventurer should hand over spare gear and trophies and should bet on things that they can afford to improve. The other heroes of the surface should bet only on the decision of their brains and within their gold.

#### Scenario: The adventurer has been updated
- **WHEN** she's got a better piece of clothing at auction than Ty's, and she's got enough gold.
- **THEN** she puts her on and puts her on if she wins.

#### Scenario: The Alien Hero
- **WHEN** the other player's hero sees the lot
- **THEN** he only bets if his brain decides to bet, and no more gold.

### Requirement: Selling trophies to a blacksmith
A blacksmith in the workplace SHALL buy all the "Evidence of the Work" from the hero's backpack with one 2 gold per unit. With six or more busy cells, the hero must prefer the blacksmith to an auction to sell trophies if the blacksmith is working. In normal trading, the hero must also sell trophies if he is already with a working blacksmith.

#### Scenario: Trophies are back at auction
- **WHEN** the auction returned the hero unsold “Evidence”
- **THEN** the next time you sell your trophies, you go to the working blacksmith, and if you're missing, you leave the trophies in your backpack until you sell them to the blacksmith, and that's what happens when you download the game.

#### Scenario: Backpack is almost full, and the lot is still at auction
- **WHEN** the backpack has six or more cells, it has "Evidence", the blacksmith works, and the other lot is still at auction.
- **THEN** the hero can sell the blacksmith all the trophies from the backpack, and the lot stays at auction until the auction is over.
