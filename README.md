# assignment1
First R assignment

## RSI Viewer
Shows the hourly, daily and weekly RSI (14) for any stock ticker.

    python3 rsi_app.py

Then open http://localhost:8000 and type a ticker (e.g. AAPL, TSLA, SPY). No extra packages needed.

### Web version
`rsi-web/index.html` is the bookmarkable web version, hosted on claude.ai. It gets prices through the SensaMarket connection.

### Hourly RSI alerts
`.github/workflows/rsi-alerts.yml` runs `rsi_alerts.py` every hour on weekdays during US market hours.
When a ticker in `watchlist.txt` moves into overbought (70+) or oversold (below 35) on the hourly, daily or weekly RSI,
it opens a GitHub issue, and GitHub emails you about it. Edit `watchlist.txt` to change the tickers.
