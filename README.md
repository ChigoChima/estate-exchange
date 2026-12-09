# Estate Exchange

A Monopoly-style property trading game for 2–6 players, with an original board and no external runtime dependencies. The browser runs the HTML interface; one shared Python server handles dice, turns, auctions and loan calculations. The game uses play money only.

## Try it on your computer

1. Extract the ZIP. Open a terminal in the extracted folder containing `server.py`.
2. With Python 3.9 or later installed, run `python server.py` (`py server.py` on Windows, or `python3 server.py` if needed).
3. Open http://localhost:8000 in your browser. Create a room. Open a second tab manually (or use a private window) and join with a different display name. The host can then start the game.

## Play over the internet

1. Deploy the extracted folder **as a web service**, not as a static site. Use the included Dockerfile, or configure a Python service to run `python server.py`. The server listens on the host-provided `PORT` (default `8000`), on all interfaces. Use `/health` for health checks.
2. Use one running instance and a host-provided HTTPS address. The host or reverse proxy needs to allow HTTP requests of at least 25 seconds for live updates. The project does not need a database, accounts, or API keys.
3. Open that HTTPS address, enter a name, and select **Create room**. Select **Copy invite** and send the link to friends. They enter a different name and select **Join room**. The host starts once everyone is in.

Do not share the localhost address with remote players. It only points to the computer on which it is opened. Opening index.html directly does not run multiplayer.

## Gameplay highlights

- Unowned deeds: Buy or Auction. Walk Away skips both and exists once across both decks. Two targeted Jail cards are available across both decks. Custom cards are removed when used.
- Auctions: Any active player can participate, including the triggering player and jailed players. Open at $1, enter any higher whole-dollar amount within available cash, or fold until the next auction. The last standing bid wins; all-fold without a bid leaves the deed unowned.
- Loans: Enter a whole-dollar amount up to 150% of current cash, rounded down. One open loan at a time. Each subsequent own turn charges 10% of principal (in cents), capped at the outstanding balance. Pay the balance early on your own turn, or let the deductions close it. Loans and asset transactions are paused during auctions.
- Select a tile to view its deed, build, sell a building or manage its mortgage. Trades in this version support cash and one deed per side, not cards. The first player is selected by highest server-generated dice roll.

## Hosting limitations

Rooms are held in memory. Restarting the server clears matches. Unused rooms are eligible for removal after 24 hours. Refreshing the same tab during a live server session restores that player's seat. Keep the tab available if you disconnect; the game waits for the player whose action is needed. There is no public matchmaking or cross-device account recovery. This build is intended for small private games, not a public matchmaking service.

## Tests

Run `python -m unittest -v` to check core game rules and local multiplayer synchronization.
