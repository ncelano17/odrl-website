# OverDrive Racing League website

Shows standings, races, drivers, teams and history straight from the league's Google Sheets. It checks the sheets about every 30 minutes and never changes them.

## First-time setup

1. **Settings, Secrets and variables, Actions, New repository secret.** Add two secrets, each holding the full link to a sheet:
   - `ODRL_SEASON_SHEET`: the current season's sheet
   - `ODRL_HISTORY_SHEET`: the all-time wins and champions sheet

   Both sheets must be shared as "Anyone with the link, Viewer". The links are kept secret because the sheets hold real names. Never put them in a file here.
2. **Settings, Pages, Source:** choose "GitHub Actions".
3. **Actions, Update the website, Run workflow.**

## Everyday jobs

| To do this | Do this |
|---|---|
| Update now instead of waiting | Actions, Update the website, Run workflow |
| Add a team logo | Put the picture in `odrl/static/logos/`, then type its file name in the `logo` column of `data/teams.csv` |
| Change how many drivers the points ticker shows | `[:10]` on the `ranks` line in `odrl/render.py` |
| Change the ticker speed | The `25` in `odrl/static/ticker.js` (pixels a second, lower is slower) |
| Change the power rankings | The settings at the top of `odrl/rank.py`: the share each part gets, how much each recent race counts, the stage points bonus, and what a win, top 5, top 10, stage win or pole earns |
| Change a team's name or color | Edit `data/teams.csv`. A team without a logo shows its `plate` letters in its color on black |
| Count a team's championships under an old name | Type the old name in the `past` column of `data/teams.csv` (one name, or several with a vertical bar between them) |
| Link a team to its parent team | Type the parent's code in the `parent` column of `data/teams.csv`. The team is then shown on the parent's page, under its own logo |
| Link a driver to their all-time wins | Add a line to `data/names.csv`: this season's gamertag, then the one in the all-time list |
| Show a gamertag differently from the sheet | In `data/names.csv`, type the new spelling in the `show_as` column of that driver's line |
| Change a qualifying time, the season number, the playoff rules or the Discord link | Edit `odrl/config.py` |
| Change what a license grade means | `LICENSES` in `odrl/config.py`. The grades themselves come from the Licenses tab. A driver has one grade, so typing it under any series shows it everywhere |
| Remove the yellow "Preview" bar | In `odrl/config.py`, change `PREVIEW = True` to `PREVIEW = False` |

## If GitHub emails you that a run failed

The website is still up, showing the last good version. Open the run and read the red line. It names the tab and row to fix, for example a renamed tab, a race marked Complete with no winner, or a real name typed where a gamertag belongs. Fix the sheet and the next run picks it up.

## If updates stop

GitHub pauses scheduled runs after 60 days with no change to this repository. Go to Actions, Update the website, and press "Enable workflow".
