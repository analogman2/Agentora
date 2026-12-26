# Spec: Agentora as a Music Assistant app

Status: **draft, nothing built** (2026-12-26), except the song copies in Jellyfin (`tools/export_library.py`).
Checked against Music Assistant (MA) 2.11.2, the Home Assistant add-on on 10.0.1.6. Points marked *(to test)* are not proven.

## What it is

Agentora shows up inside MA as a music source: its stations, songs and playlist play on any speaker in the house, Hermes and
Home Assistant can start them, and a page inside MA has the radio's buttons. Agentora keeps making the music on the
desktop; MA only browses, plays and sends commands.

**Not goals:** moving song generation into MA, replacing the radio page, photo songs in MA (they stay private).

## What works without an app

| Want | How | Missing |
|---|---|---|
| Play finished songs | Jellyfin → MA. Songs are albums by station, artist "Agentora" | new songs appear only after an export and a scan; no ♡ or 👎 back to Agentora |
| Play the live radio | add `http://10.0.1.226:7861/stream.mp3` to MA as a radio station *(to test)* | the radio must already be on; no station choice, title or skip |

If that is enough, stop here: it needs no code to maintain.

## The app: an MA music provider named `agentora`

MA calls these add-ins *providers*: a Python folder with `manifest.json`, `strings.json` and the code. It talks to Agentora's
existing API over the home network. Setup asks for one thing, Agentora's address.

| In MA | Agentora call | Phase |
|---|---|---|
| Radio: one entry per station, with its picture | `GET /api/radio/state`, `/api/radio/stations/<id>/art` | 1 |
| Play a station | `POST /api/radio/power` `{on, station}`, then the stream on :7861 | 1 |
| Title and cover while it plays | poll `/api/radio/state` (`stream.now`), as MA's Radio Paradise provider does | 1 |
| Songs, search | `GET /api/radio/songs` (already leaves private songs out), audio from `/files/<id>/song.mp3` | 2 |
| "Agentora playlist" | `GET /api/radio/playlist`, `POST` to add or remove | 2 |
| ♡ in MA teaches the station | `POST /api/radio/feedback` `keep` | 2 |
| A page in MA: skip, 👍 👎, "make one like this" | `skip`, `feedback`, `stations/<id>/song` through the provider | 3 |

### Things that shape the design

1. **There is one broadcast.** Picking a station changes it for everyone listening, in the car too. Proposal: if somebody else is
   listening (`/api/radio/listeners`), MA joins the current station and says so, instead of switching it.
2. **Starting the radio uses the GPU.** Playing a station from MA turns the radio on and it starts recording songs. MA stopping
   should turn it off only if MA turned it on and nobody else is listening.
3. **Skip lags.** The stream sends a 15 s cushion and speakers buffer more, so a skip is heard late. Reconnecting after a skip, as
   the radio page does, should help *(to test)*.
4. **The page can't be the radio page in a frame.** MA serves provider pages sandboxed: no cookies, storage or downloads, so
   Agentora's sign-in won't work there. It has to be a small page of its own that talks to the provider.
5. **No sign-in on the calls above.** They answer any device on the home network today. The app relies on that; if they get
   sign-in later, the provider needs a token.
6. **Desktop off or restarting:** the provider reports itself unavailable; the Jellyfin copies still play.
7. **Songs twice.** With both sources on, phase 2 shows each song from Jellyfin and from Agentora. Choose one: keep Jellyfin for
   songs and skip the song rows of phase 2 (recommended), or hide the Agentora folder from Jellyfin.

### Getting it into MA

This is the main obstacle. The add-on loads extra providers only from MA's **community catalog**, or from a developer folder given
on the server's command line, which I found no add-on setting for *(to confirm)*. A folder copied in by hand is ignored.

| Way | Cost |
|---|---|
| **A. Community catalog** | A public repo with an open source licence, GitHub releases, and acceptance by the MA team (automatic checks plus an AI reading). A provider for one household's app may not be accepted. Only the thin provider would be public, not Agentora. |
| **B. A second MA server on the desktop**, started with the developer folder | Private and immediate. Good for building and testing; a poor permanent home (two servers competing for the same speakers). |
| **C. No provider:** a small script uses MA's API to add the stream as a radio station; HA scripts pick the station | Private, survives updates. No per-station entries with live titles unless we serve them, no page. |

## Recommendation

1. **Now:** Jellyfin for songs, plus the live stream as one radio station. Try it on real speakers for a week.
2. **If you miss choosing stations:** way C, one HA script per station, which Hermes and voice can also use.
3. **Build the provider only if you want the page and live titles.** Phase 1 with B for testing, then submit with A.

Done for phase 1 means: every station plays on a speaker from MA, titles follow the songs, someone listening elsewhere is not
switched, and stopping in MA leaves the radio as it was found.

## Decisions for JT

1. Is Jellyfin plus the live stream enough, or do you want the full app?
2. If the full app: is a public GitHub repo for the provider all right?
3. When someone else is listening, should MA join their station (proposed) or take over?
