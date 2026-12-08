# NetClicks RFP Finder
Free version of a paid RFP feed. Every day at 5 AM ET a GitHub Action runs `finder.py`:
CanadaBuys open tenders + Bing searches (via Scrapling) over procurement portals, bid boards and org sites.
An NVIDIA model reads each page, pulls out open website RFPs, estimates missing budgets and scores NetClicks fit.
Dashboard: https://ari-builds.github.io/rfp-finder/ . Pipeline status is saved in your browser.
