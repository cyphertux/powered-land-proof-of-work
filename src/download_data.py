"""Download the Coin Metrics community data used in section 4 of the paper.

Source: Coin Metrics Community Network Data, https://github.com/coinmetrics/data (csv/btc.csv).
The file is not redistributed in this repository; it remains under Coin Metrics' licence.
The analysis uses January 2014 to April 2026, so a later download gives the same results
as long as Coin Metrics does not revise that history.
"""
import urllib.request
from paths import RAW

URL = 'https://raw.githubusercontent.com/coinmetrics/data/master/csv/btc.csv'
target = RAW / 'btc.csv'
if target.exists():
    print('already present:', target)
else:
    print('downloading', URL)
    urllib.request.urlretrieve(URL, target)
    print('saved to', target)
