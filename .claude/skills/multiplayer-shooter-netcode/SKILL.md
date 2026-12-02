---
name: "multiplayer-shooter-netcode"
description: "Multiplayer networking for browser shooters: authoritative server, tick rate, client prediction and reconciliation, entity interpolation, lag compensation for hit registration, snapshots and compression, WebSocket, WebRTC and WebTransport, hosting, matchmaking basics and anti-cheat. Use when adding or debugging online multiplayer in a shooter."
---

# Multiplayer shooter netcode

Online shooters are the hardest networking problem in games because they are fast and competitive. Decide early. Adding multiplayer to a finished single-player game means rewriting most of it. Movement comes from tactical-fps-movement and shooting from gunplay-and-ballistics. Both must be written as deterministic step functions for this to work.

## State the cost first

- A real server is required. A static host such as GitHub Pages serves files only. The game server runs elsewhere (a small cloud VM, Fly.io, Railway, Render or similar) and costs money or uses a limited free tier.
- For 2 to 4 friends in co-op, a simpler peer-to-peer design with one player as host is acceptable.
- For competitive play, use a dedicated authoritative server.

## Architecture

- Authoritative server: the server runs the real game simulation. Clients send inputs. The server sends back the state. Clients never decide hits, damage, positions or ammo.
- Run the same movement and weapon code on client and server. Write it in plain JavaScript modules with no rendering dependency so Node can run it. Rapier runs in Node too.
- Server tick rate: 30 Hz is workable, 60 Hz is good for a shooter. Snapshot send rate 20 to 30 Hz.

## Transport

- WebSocket: simplest, works everywhere, but it is TCP. A lost packet stalls everything behind it, which causes hitches on poor connections. Fine to start with.
- WebRTC data channels in unreliable, unordered mode: UDP-like, the right behavior for game state. More setup, and needs a signaling step. Libraries such as geckos.io wrap this for client-server use.
- WebTransport: newer UDP-like option over HTTP/3. Check current browser support before relying on it.
- Use unreliable delivery for snapshots and inputs, and reliable delivery for events that must arrive (chat, kills, round changes).

## Client prediction

Without prediction the player's own movement lags by the round trip time and the game feels broken.

1. Each client tick, sample input, give it a sequence number, apply it locally at once and send it to the server.
2. Keep a buffer of inputs the server has not yet confirmed.
3. Each server snapshot includes the last input sequence it processed for this client and the resulting authoritative state.
4. On receipt, set the local player to the server state, then re-apply all unconfirmed inputs from the buffer. This is reconciliation.
5. If the corrected position differs slightly from what was shown, smooth the visual over about 100 ms instead of snapping.

This only works if the movement step is deterministic and uses a fixed timestep on both sides.

## Entity interpolation

- Other players are shown in the past. Buffer their snapshots and render about 100 ms behind (two to three snapshots), interpolating between the two snapshots that surround the render time.
- Interpolate position linearly and rotation spherically. Carry animation state and stance in the snapshot.
- If snapshots stop arriving, extrapolate briefly (up to about 250 ms), then freeze.
- Never render others at their latest received position directly. It stutters.

## Lag compensation

Because others are shown in the past, the player aims at where enemies were. The server must account for that or shots at visible enemies miss.

1. The server stores a history of hitbox positions for every player for the last second.
2. A fire message includes the client's render time for other entities (or the server derives it from ping and interpolation delay).
3. The server rewinds all other players' hitboxes to that time, performs the hit test, then restores them.
4. Cap the rewind at about 200 to 250 ms so very laggy players do not get unfair hits.

The accepted trade-off: a player can be hit shortly after reaching cover on their own screen. Every major shooter makes this choice.

## What the client may do at once

- Play own muzzle flash, recoil, sound and tracer immediately.
- Show impact effects on the world immediately.
- Show hit markers and damage only when the server confirms. Predicted hit markers that turn out false feel worse than a short delay.
- Predict own reloads and weapon switches, corrected by the server if they disagree.

## Snapshots and bandwidth

- Binary messages, not JSON, once past the prototype. Use ArrayBuffer and DataView or a schema library.
- Quantize: positions to centimeters in 16-bit values relative to the map, angles to 16 bits or less.
- Delta compression: send only what changed since the last snapshot the client acknowledged.
- Interest management: do not send players and events that are far away or fully hidden. This also blunts wallhacks.
- Target a few kilobytes per second per player.

## Clocks and timing

- Synchronize a clock: measure round trip time with ping messages, estimate the offset between client and server time, and smooth it.
- Run the client's simulation slightly ahead of the server so inputs arrive just in time. Adjust the lead from measured ping and jitter.
- Show ping and packet loss in a debug overlay.

## Game flow

- Server owns round state: warm-up, live, end, scores, spawns, timers.
- Late joiners receive a full state message, then deltas.
- Handle disconnects: remove after a timeout, allow reconnect within a window.
- Lobby and matchmaking can start as a room code that players share.

## Anti-cheat basics

- The server validates everything: movement speed and position changes, fire rate, ammo, line of fire, cooldowns.
- Never trust a client's claim to have hit someone. The client sends aim direction and the server decides.
- Do not send data the client should not know.
- Rate-limit messages and reject malformed ones.
- Browser clients can be modified by anyone. Server authority is the only real defense.

## Testing

- Simulate bad networks from day one: add artificial delay (100 to 200 ms), jitter and 2 to 5% packet loss on the server or with browser dev tools.
- Run two clients side by side and watch the same event on both.
- Draw debug views: server position of the local player as a ghost, rewound hitboxes at the time of each shot, interpolation buffer size.
- Bots that send random inputs find desyncs and crashes fast.

## Peer-to-peer option for small co-op

- One player's browser is the host and runs the authoritative simulation. Others connect by WebRTC (PeerJS simplifies this).
- Same prediction and interpolation rules apply to the non-host players.
- Limits: the host has no lag and an advantage, the game ends if the host leaves, and cheating by the host cannot be prevented. Acceptable among friends.

## Review checklist

- Does the server decide all hits, damage and positions?
- Is the movement step identical and fixed-rate on client and server?
- Does the local player feel instant at 150 ms ping?
- Are other players smooth at 150 ms ping with 3% loss?
- Do shots at visible enemies register through lag compensation, with a rewind cap?
- Is bandwidth measured and bounded?
- Has it been tested with simulated bad connections and with a modified client?