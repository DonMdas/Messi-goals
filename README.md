# Every Messi Goal

An interactive page with all 937 official goals Lionel Messi scored for Barcelona, Argentina, Paris Saint-Germain and Inter Miami, from 1 May 2005 to 1 November 2026. Pick any goal to watch its path drawn on the pitch (pass, run, shot, finish), read a description, and see running counts and milestones.

It is a single static page (`index.html`) with no server or build step needed to host it.

## Deploy on GitHub Pages

1. Push this folder to a public repository (for example `messi-goals`).
2. In the repository, open **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to *Deploy from a branch*, pick the `main` branch and the `/ (root)` folder, then **Save**.
4. After a minute or two the site is live at `https://<your-username>.github.io/messi-goals/`.

## Updating the data

The page is generated from the files in `build/`:

| File | What it holds |
| --- | --- |
| `raw_goals.txt` | One goal per line: career number, minute, final score, opponent, H/A/N, result, body part, goal type, assist, date, competition |
| `intl.txt` | Argentina goals with venue and the score after each goal |
| `template.html` | The page itself, including the hand-placed paths and write-ups for signature goals (`const SIG`) |

To add new goals, append lines to `raw_goals.txt` (and `intl.txt` for Argentina goals), then run:

```sh
cd build
python3 build.py      # checks the data and writes data.json
python3 assemble.py   # writes ../index.html
```

`build.py` stops with an error if the career numbering has a gap or the Argentina list does not line up.

## How the paths are drawn

There is no public tracking data for most of these goals, so every path is a reconstruction. 40 signature goals have their pass, run, shot and finish placed by hand from match reports. Every other path is modeled from the recorded goal type, body part and assist. Each goal card on the page says which kind of path it shows.

## Data sources

- Goal-by-goal records: [messivsronaldo.app](https://www.messivsronaldo.app/messi-all-goals/)
- Argentina venues and running scores: Wikipedia, [List of international goals scored by Lionel Messi](https://en.wikipedia.org/wiki/List_of_international_goals_scored_by_Lionel_Messi)

Fonts load from Google Fonts. This is a fan project with no affiliation to Lionel Messi or any club.
