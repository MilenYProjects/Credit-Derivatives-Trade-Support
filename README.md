# ATLAS · Credit Derivatives Trade Support

**Personal project by Milen Yadav**

A Python workstation for investigating booking errors and cash discrepancies across 300 synthetic trades. The opening portfolio has 25 exceptions, including 11 critical cases under the demo rules.

## Try the guided case

Open the **Website** link in the repository's About section if enabled, or download [index.html](index.html) and open it in a browser. The browser demo walks through CR-001 only. No installation or sign-in is required.

### How one extra zero changes reported risk

A ticket and confirmation show $10m of protection bought against Cedar Rail. A manual entry records $100m. The desk could make hedging decisions based on $90m of protection it doesn't have.

| Measure | Ticket | Booking | After correction |
|---|---:|---:|---:|
| Protection | $10m | $100m | $10m |
| Annual premium paid | $100k | $1m | $100k |
| CS01 per bp | $4,500 | $45,000 | $4,500 |

The model assumes 4.5 years of risky duration, 40% recovery and an illustrative MTM of −0.6% of signed cover. All records, risk feeds and approvals are simulated. The project includes no client data or live trading connections.

## Run the full desktop edition

Download the repository using **Code → Download ZIP** and extract it. Use Python 3.9+ with Tkinter. Open a terminal in the extracted folder.

Windows
```powershell
py ATLAS_Credit_Derivatives_V3.py
```

macOS or Linux
```sh
python3 ATLAS_Credit_Derivatives_V3.py
```

You can also run the file in PyCharm. Use the same command with the `--test` option to check the workflow without opening the window.

Select CR-001, click **Investigate**, then **Review evidence**. Select **Manual booking**, propose the fix, simulate approval, apply the correction and recheck. Export the session before closing to retain the history.

## Cases to explore

| ID | Product | Investigation |
|---|---|---|
| CR-007 | Single-name CDS | $800k difference in credit-event proceeds |
| CR-101 | iTraxx Main | Wrong index series |
| CR-241 | Index option | Payer booked as receiver |
| CR-271 | Bond total return swap | $100k reset cash discrepancy |
| CR-291 | Index tranche | Incorrect loss layer |

Six cases support simulated corrections. Nineteen remain open for additional evidence. The desktop edition uses linked single-name CDS scenario calculations and illustrative risk snapshots for other products. The browser walkthrough uses a fixed sequence and has no connection to a live approval system.
