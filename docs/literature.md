# What research says about FPL points, and what we do with it

**Result:** most research findings are already in the model, or are too small to use. Three give work: team news (step 12), penalty takers (steps 1.6 and 4.3), and an error measure by outcome band (step 4.2).
Review made 30 Nov 2026: web search of papers, analysts and data sites. Each finding links to the driver map (`docs/drivers.md`).

**Strength:** strong = several studies or a large data set · medium = one good study · weak = one analysis or opinion.
**Action:** covered (the model has it) · test (step 4.3 or a challenger variant) · build (a planned step) · ignore (too small, or no edge).

## Summary
| # | Finding | Strength | Driver | Our status | Action |
|---|---|---|---|---|---|
| 1 | Home advantage is real: with fans, home teams won 0.39 points per match more than away teams. Without fans it was about half. | strong | B2 | One league-wide home factor from xG (+23%). Our back-test: no bias left at home or away. | covered |
| 2 | Independent Poisson goals give too few 0-0 and 1-1 draws (the Dixon–Coles correction). | strong | C1 | Plain Poisson. The correction does not change one team's clean-sheet chance (see below). | ignore for points; note for step 6 |
| 3 | Fixture congestion raises muscle injuries but has no, or very little, effect on team results. Strikers and wide midfielders rotate more. | strong | A1, A3 | Step 9 is planned. | build step 9 for minutes, not for team strength |
| 4 | Betting markets are strong forecasts. A good statistical model can add to them, and the reverse. | strong | team level | Polymarket blend planned, weights from the Track record. | keep the plan |
| 5 | Finishing (goals − xG) barely repeats from season to season. Chance creation repeats. | strong | B7 | Finishing factor 1.0 (step 3c). | covered |
| 6 | Assists barely repeat from season to season. Key passes (xA) repeat better. | medium | B3 | Rates use xA. | covered |
| 7 | A team that leads takes fewer shots. A team that trails takes more. | strong | A6, B1 | Team xG includes it on average. Not per match. | test A6 (step 4.3) |
| 8 | A penalty is worth about 0.78 xG. Penalties gave about 8% of Premier League goals in 2023/24, and about 0.29 were awarded per match. Who wins a penalty is mostly random. | strong | B4 | Not in the model. A change of taker is lost. | build 1.6, test 4.3 |
| 9 | Referees give the home side fewer yellow cards when a crowd is present. VAR did not change the number of cards. | strong | cards | Cards per 90 minutes. | ignore (−1 point, rare) |
| 10 | The "new manager bounce" is mostly regression to the mean. One analysis finds a small effect for permanent appointments at stronger clubs. | medium | A5 | Not in the model. | test A5 for minutes only (step 4.3) |
| 11 | Promoted clubs lose about a third of their xG for, and concede about 70% more xG, compared with their promotion season. Promoted clubs differ a lot (2025/26: one finished 7th). | medium | team level | Promoted clubs start at the relegated clubs' average (step 3a.1). | re-test after the season |
| 12 | An open FPL model (OpenFPL) equals a leading paid model overall. It is better for players who score 3+ points, and worse for 0-point players: it does not know who starts. | medium | A4 | Our misses show the same gap (below). | build step 12; add the outcome-band error (step 4.2) |
| 13 | Skill in FPL is real but small against luck. Points totals correlate 0.42 between seasons. About 6.5% of top-10k managers repeat the next season. A "smart sub-crowd" chosen in advance beats the whole crowd. | strong | — | Step 1.5 on hold. | test top managers' moves when 1.5 restarts |

## Notes per finding
1. **Home advantage.** A study of 4,844 matches in 11 countries found that home advantage almost halved without fans [1]. The home bias in yellow cards also disappeared without a crowd [7].
   Our model fits one home factor for the league from xG. Back-test check, 30 Nov 2026 (90,460 player-matches): real − projected points is −0.011 away and −0.019 at home (±0.009 each). Players who play 60+ minutes score 10% more at home; the model projects 11% more.
2. **Dixon–Coles.** The correction moves chance between the scores 0-0, 1-0, 0-1 and 1-1 [2]. One team's chance to concede 0 stays the same: the extra 0-0 draws come from the 1-0 wins. So clean sheets and goals do not change (our arithmetic).
   It changes only the link between the two teams in one match. That matters to the optimizer (step 6) when it simulates players from both teams of one match.
3. **Fixture congestion.** A meta-analysis found no effect on total distance run [3]. An 11-season Champions League study found more muscle injuries but no, or very little, effect on team results [4]. A study of Premier League and La Liga clubs found that Europa League clubs did not do worse in the league [5].
   The effect for FPL is minutes. Coaches rotate, and strikers and wide midfielders rotate most [6]. So step 9 should predict who rests, not lower the team's strength.
4. **Betting markets.** An exchange gave more accurate forecasts than bookmakers over 5,478 matches [8]. For two Premier League seasons, a standard model's scoreline forecasts added information to the bookmakers' odds [9]. The right test is whether a model adds information to the closing price [10]. Our plan does this: a part stays only if the Track record shows a smaller error.
5. **Finishing.** An empirical-Bayes study found almost no season-to-season correlation of goals ÷ xG [11]. Over 30+ matches, xG repeats with a factor of about 0.6; goals ÷ xG repeats with about 0.1, and only with 60+ shots [12]. This agrees with step 3c.
6. **Assists.** Assists did not repeat from season to season. Key passes predicted the next season's assists better [13]. This agrees with our use of xA.
7. **Game state.** A team that leads by one goal takes fewer shots than its opponent. A team that trails takes more [14]. For FPL this can mean: a big favourite takes its stars off early (driver A6). Step 4.3 tests A6 with the minutes of players in teams with a high win chance.
8. **Penalties.** Every penalty is about 0.78 xG, and penalties gave about 8% of goals in 2023/24 [15]. About 0.29 penalties per match were awarded in 2023/24 [16]. An analysis found that penalties won are mostly random [17].
   Our arithmetic from these numbers: a team gets about 0.145 penalties per match, so about 0.11 xG per match for the taker. That is about 0.55 points for a midfielder and 0.45 for a forward. The model already includes the penalties a taker took in the past. It misses a new taker: step 1.6 saves the order each day.
9. **Referees.** The crowd makes referees give the home side fewer yellow cards. VAR did not change the number of yellow cards or goals [7]. A card is −1 point. Not worth a model part.
10. **New manager.** Several studies find that the bounce is regression to the mean: a team that changes its manager is often at a low point [18, 19]. A short FPL analysis found a small effect for permanent appointments at stronger clubs [20]. For FPL the change may be in roles and minutes, not in team strength. Step 4.3 tests the minutes misses in the first 6 matches after a change.
11. **Promoted clubs.** From 2017/18, promoted clubs had about 33% less xG for and about 72% more xG against than in the Championship [21]. In 2025/26 one promoted club finished 7th with 54 points [22]. Our one start value for all promoted clubs may be too crude. Re-test after this season, with all three clubs' errors.
12. **OpenFPL.** Ensembles per position, trained on FPL and Understat data, with averages over the last 1, 3, 5, 10 and 38 matches [23]. One gameweek ahead, against a paid model: error 1.517 against 1.594 for players who scored 3–4 points, 5.142 against 5.172 for 5+ points, but 0.818 against 0.689 for 0 points.
    The author links the 0-point gap to missing start information: FPL's data does not say who will start. Our own test (below) found the same: late team news causes the minutes surprises.
    Action: add the error by outcome band (0 points, 1–2, 3–4, 5+) to the Track record (step 4.2). Then we can compare with OpenFPL in its own terms.
13. **Skill and crowds.** Managers' points totals correlated 0.42 between 2017/18 and 2018/19, and the top tiers led through the whole season [24]. About 6.5% of top-10k managers repeated the next season [25]. A smaller, smarter crowd, chosen in advance, beat the whole crowd [26].
    An early Bayesian agent ranked near the top 1% against 2.5 million managers [27]. This supports step 1.5: the moves of proven top managers may be a signal. Test it in step 4.3 when 1.5 restarts.

## Our own tests (30 Nov 2026, step 3d's back-test, 4 seasons)
- **Big misses** (8+ points above the projection): 969 of 90,460 player-matches. By part: goals and assists above the chances 41%, bonus 22% (it follows the goals), more chances than projected 15%, minutes 9%, clean sheets 9%, other 4%. So about two thirds is luck.
- **Hot form (driver B8):** the last 3 matches' xG and xA against the model's rate do not predict extra chances (slope 0.007 ± 0.013 per 90 minutes). The model already uses form. B8 is tested: no gain.
- **A regular teammate flagged out at the deadline:** the minutes model is right for the bench players at his position (real − model −0.003 ± 0.004).
- **A regular who drops out after the deadline (not flagged):** bench players at his position play 60+ minutes in 12.9% of matches; the model gives 7.6%. This explains 46% of the minutes surprises in the big misses. Only team news can catch it (step 12).

## Data sources checked
- **FBref** (fbref.com): lost its advanced data (xG, xA) on 20 Jan 2026, after its data provider ended the feed [28]. Basic data stays: results, line-ups, minutes, also in cups and Europe.
  Possible use: minutes in other competitions for step 9. Before any use, read FBref's terms and its limits for automated requests.

- **Football-Data.co.uk** (football-data.co.uk): free CSV files per season, Premier League file `E0`, back to 1993/94 [29].
  Columns: results, shots, shots on target, corners, fouls, cards, referee, and odds from several bookmakers (Pinnacle, market average and maximum):
  match result, over/under 2.5 goals, Asian handicap. Closing odds (the last odds before kick-off) have a "C" in the column name [30].
  Use: a back-test of the market blend on past seasons, before any live gameweek. From the odds we get each team's expected goals and clean-sheet chance.
  Look-ahead: closing odds include team news after our deadline. A fair back-test uses the earlier odds columns. Check the collection time in the site's notes first.
  The site says "All Rights Reserved". Read its terms before we save its files in this public repo.
- **football-data.org**: a REST API with a token. Free plan: 12 competitions, delayed scores, 10 requests per minute [31, 32]. Fixtures, tables, squads, line-ups and substitutes [33].
  No player statistics on the free plan [34]. Not confirmed: whether the FA Cup, EFL Cup or Europa League are in the free 12.
  Possible use: line-ups of midweek European matches for step 9 (who played midweek). Decide when step 9 starts. The token goes in GitHub Actions secrets.

## Sources
1. Leeds and Northumbria universities (2021), home advantage without fans: https://www.leeds.ac.uk/news/article/4894/how_empty_stadiums_affected_football_during_pandemic and https://northumbria.ac.uk/about-us/news-events/news/football-without-the-fans-new-study-reveals-effect-of-empty-stadiums-during-pandemic
2. Dixon and Coles (1997) correction, described in: https://arxiv.org/pdf/2508.20075 and https://statsultra.com/dixon-coles-model/
3. Julian, Page and Harper (2020), fixture congestion meta-analysis, Sports Medicine: https://pmc.ncbi.nlm.nih.gov/articles/PMC7846542
4. Br J Sports Med (2013), congestion and injuries, 11-year UEFA Champions League injury study: https://pubmed.ncbi.nlm.nih.gov/23851296/
5. Keele University (2019), Europa League and domestic results: https://www.keele.ac.uk/natsci/facultynews/2019/february/mythbusting/football.php
6. University of Huddersfield (2020), congestion and rotation: https://www.hud.ac.uk/news/2020/november/football-fixture-congestion-new-study/
7. NBER working paper w28894 and CEPR DP16427, referees, crowds and VAR: https://nber.org/system/files/working_papers/w28894/w28894.pdf and https://repec.cepr.org/repec/cpr/ceprdp/DP16427.pdf
8. Franck, Verbeek and Nüesch (2010), International Journal of Forecasting: https://unifr.ch/tim/en/assets/public/uploads/Publication%20list/2010/IJoF_Franck_Verbeek_Nuesch.pdf
9. Reade, Singleton and Vaughan Williams (2020), Economic Issues: https://research.reading.ac.uk/football-research/?p=664
10. Pitcan (2026), structural model and the closing price: https://arxiv.org/pdf/2608.11505
11. American Soccer Analysis (2023), shooting overperformance: https://www.americansocceranalysis.com/home/2023/8/28/the-replication-project-measuring-shooting-overperformance
12. Analytics FC / Evidently (2025), persistence of xG and finishing: https://evidently.substack.com/p/how-can-we-tell-if-a-footballer-will
13. StatsBomb, key passes and assists: https://statsbomb.com/?p=72480
14. StatsBomb, score effects: https://statsbomb.com/?p=71308
15. Premier League, penalties: https://premierleague.com/news/4029218
16. The Analyst (May 2024), penalties: https://theanalyst.com/2024/05/premier-league-penalties-like-free-goal
17. Fantasy Football Scout (2020), penalties in FPL: https://www.fantasyfootballscout.co.uk/2020/10/01/how-important-are-penalties-in-fpl-and-which-premier-league-players-take-them
18. Tinbergen Institute discussion paper (2025), outcome bias and manager replacement, with a review of earlier studies: https://papers.tinbergen.nl/25054.pdf
19. Stachniak and Wolak (2025), managerial turnover: https://managementpapers.polsl.pl/wp-content/uploads/2025/04/218-Stachniak-Wolak.pdf
20. Fantasy Football Scout (2024), new manager bounce: https://www.fantasyfootballscout.co.uk/2024/11/22/is-the-new-manager-bounce-a-real-thing
21. Unexpected Goals, projecting promoted teams: https://unexpectedgoals.substack.com/p/how-to-project-newly-promoted-teams
22. 11v11, promoted teams 2025/26: https://www.11v11.com/can-promoted-teams-defy-premier-league-match-predictions/
23. Groos (2025), OpenFPL: https://arxiv.org/html/2508.09992v1 (code: https://github.com/daniegr/OpenFPL)
24. O'Brien, Gleeson and O'Sullivan (2021), skill in FPL, PLoS ONE: https://pmc.ncbi.nlm.nih.gov/articles/PMC7928501 (preprint: https://arxiv.org/abs/2009.01206)
25. FPL Review (2021), top 10k repeat rate: https://fplreview.com/?p=23707
26. Goldstein, McAfee and Suri (2014), the wisdom of smaller, smarter crowds: https://microsoft.com/en-us/research/?p=166548
27. Matthews, Ramchurn and Chalkiadakis (2012), AAAI: https://ojs.aaai.org/index.php/AAAI/article/view/8259
28. Reports on FBref's loss of advanced data (2026): https://www.theixsports.com/?p=34748 and https://awfulannouncing.com/soccer/sports-reference-pulls-advanced-data-agreement-violation-dispute.html
29. Football-Data.co.uk home page and an overview of its files (seasons from 1993/94): https://football-data.co.uk and https://sports-models-kb.pages.dev/football-data-co-uk
30. Football-Data.co.uk column notes, as used by the soccerdata package: https://soccerdata.readthedocs.io/en/latest/datasources/MatchHistory.html
31. football-data.org API policies (rate limits): https://docs.football-data.org/general/v4/policies.html
32. football-data.org free plan summary (2026): https://www.thestatsapi.com/blog/football-data-org-free-tier-limits-2026
33. football-data.org home page: https://www.football-data.org
34. Comparison of football-data.org plans (2026): https://www.thestatsapi.com/blog/thestatsapi-vs-football-data-org
