# Sunday Scar Tissue

[Open the app](https://kaito41418-ux.github.io/sunday-scar-tissue/)

Can a Dallas fan safely turn off the TV with five minutes left and an 80% win probability? Dallas lost 15 of 235 games fitting that scenario, with one tie. Set a different clock or probability, compare all 32 NFL franchises, and open the original plays behind the Dallas reversals. The study covers 7,015 regular-season and postseason NFL games in 2000–2025.

## Run locally

Serve the static files over HTTP. No build step or API credentials are needed.

```sh
python -m http.server 8000 --directory dist
```

Open http://localhost:8000. See [data sources and reproduction](scripts/DATA.md) for the play filters, original data, pinned hashes, missing games and full rebuild command. Each team contributes at most one observation per game per scenario. The probability chart samples events in order, with equal horizontal space between observations.

## Credits

Code is MIT licensed. The derived game data and play descriptions are credited to nflverse under CC BY 4.0. Two bundled fonts, Barlow Condensed and IBM Plex Mono, are distributed under their included SIL Open Font Licenses. The editorial television photograph is an AI-generated illustration. This independent entry was created for [POIDH bounty 1571](https://poidh.xyz/base/bounty/1571).
