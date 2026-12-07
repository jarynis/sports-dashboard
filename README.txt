PREMIER LEAGUE DASHBOARD - AUTOMATIC UPDATE BUILD 3

Purpose: hosted static dashboard with hourly data refresh. No local Python or server required on your school computer.

ONE-TIME SETUP (requires a GitHub account and repository permissions)
1. Create a new PUBLIC GitHub repository, e.g. premier-league-dashboard.
2. Upload index.html, fetch_data.py, and the .github/workflows/update.yml file, preserving the folder structure.
   Tip: easiest is to upload/extract the package via GitHub's web interface or GitHub Desktop.
3. In the repository: Settings > Actions > General > Workflow permissions: choose Read and write permissions, then Save.
4. In Actions, select 'Update Premier League data' and click Run workflow. Wait until it succeeds and data.json appears in the repository.
5. In Settings > Pages, select Deploy from a branch, branch main, folder /(root), Save.
6. Wait for the GitHub Pages site link to appear. Open it in Edge. The dashboard will read data.json from the SAME origin.
7. Updates run hourly when GitHub's scheduler runs; delays can occur. Refreshing the dashboard checks the latest published file, not ESPN directly.

LOCAL FALLBACK
If you download index.html and data.json together, open index.html in Edge and use the 'Local file fallback' chooser to select data.json. It will show the snapshot, not live updates.

LIMITATIONS
- GitHub Actions can be delayed or disabled after inactivity; the site shows its published timestamp.
- ESPN's endpoints are not a guaranteed public API and may change or block automated requests.
- The data job refuses to replace good data with empty events/standings.
- Verify fixture times and results against the official Premier League site if discrepancies arise.
- GitHub Pages hosting may be blocked by your school's network. This cannot be verified here.
- No hosting or deployment has been performed on your behalf.
