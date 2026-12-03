# Data and reproducibility

Run the following from the project root with Python 3.10 or later and pandas and NumPy installed.

```sh
python scripts/build_data.py --cache /tmp/nflverse-files --output dist/data.json
```

The first run downloads one schedules CSV and 26 compressed play-by-play files. The cache can be reused. The script checks every file against the SHA-256 values in `scripts/source-pins.json`. The schedules file is pinned to a Git commit. The hashes identify the exact play-by-play release assets used in this edition. A changed upstream asset stops the build for review.

## Counting rules

- Include completed 2000–2025 NFL regular-season and postseason games with an eligible fourth-quarter or overtime play. Missing games appear in `meta.missingGameIds`. The year is the NFL season, so the playoffs belonging to a season can fall in the next calendar year. Relocated teams stay with their franchises.
- Read nflfastR's pre-play `home_wp` and `away_wp` values. These are model estimates, not sportsbook odds. Eligible rows have a possession team, a recorded clock, valid probabilities for both teams and one of eight recorded play types. Runs, passes, kneels, spikes, punts, field goals, kickoffs and extra points qualify. Administrative rows and plays recorded as `no_play` are excluded.
- A team has one opportunity per game if its win probability meets or exceeds the selected threshold on at least one eligible play with the chosen number of minutes or fewer left in regulation. Overtime qualifies at every cutoff, including periods after the first overtime. Each team appears at most once per scenario per game. Both teams can qualify in a game that swings back and forth. Having a high win probability does not require leading on the scoreboard.
- Loss rate equals losses divided by opportunities. Ties stay in the denominator and are reported separately. The same team can have a larger loss rate at a higher threshold or a shorter cutoff because a different set of games qualifies. Small samples are particularly sensitive.
- The secondary score measures the magnitude of a late reversal in a loss. Double the difference between peak fourth-quarter/OT win probability and 50%, floor at zero, then multiply by 100. Postseason games count double. Team totals sum losses reaching the fixed 75% threshold. This authored score is separate from the empirical loss rate and is not a predictive model.
- The play description and displayed game clock identify the snap immediately **after** the model estimated the displayed pre-play probability. Dallas traces retain up to 28 evenly spaced chronological live-play samples plus the peak. Multiple plays may share a game clock. The final score comes from the schedules file, independent of the model.
- Full precision determines every qualifying threshold. Presentation probabilities in the download are rounded to six decimal places. The builder verifies that all Dallas scenario loss counts can be reproduced from the downloadable loss records.

The Dallas game filter uses the fourth Thursday of November for Thanksgiving, the schedule’s division flag for opponents in the same division that season, and the postseason game type for playoff appearances. The groups can overlap. The download includes one record per Dallas game in `dallasGames`. For each clock window, `levels` counts how many of the four ascending probability thresholds the team reached at full precision.

## Sources

The service uses nflverse schedules and play-by-play, which includes nflfastR model estimates and play descriptions. This project filtered, normalized and aggregated the source records. No team, league or data provider endorsement is implied.

- [nflverse play-by-play releases](https://github.com/nflverse/nflverse-data/releases/tag/pbp)
- [Play-by-play field dictionary](https://nflreadr.nflverse.com/articles/dictionary_pbp.html)
- [nflfastR win probability model](https://www.nflfastr.com/reference/calculate_win_probability.html)
- [nflverse schedules, source snapshot](https://github.com/nflverse/nfldata/blob/d6a83f5d8d06bccda89f617c37b601fbeb8238af/data/games.csv)
- [nflverse-data release license, CC BY 4.0](https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md)

## Dallas–Fort Worth championship comparison

The local comparison covers finals decided in calendar years 2000 through 2025, inclusive. A best-of-seven series counts once, as does a Super Bowl. The reader’s starting year is inclusive. The team name in each table row links to the title history used for that sport. The eight entries include both Dallas-area appearances in 2011: the Mavericks won the NBA title and the Rangers lost the World Series. The hockey final cancelled in 2005 generated no appearance.
