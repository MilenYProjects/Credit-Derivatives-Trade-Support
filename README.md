# Credit Derivatives Trade Support

**Milen Yadav · Personal project**

Investigate booking errors, missing cash flows and risk discrepancies across 300 synthetic trades.

## [Launch the interactive workstation ↗](https://milenyprojects.github.io/Credit-Derivatives-Trade-Support/)

[![CR-001 case preview. The ticket and confirmation show $10m of protection, but the booking shows $100m.](preview.png)](https://milenyprojects.github.io/Credit-Derivatives-Trade-Support/)

### Try a case

- **CR-001 · Booking error** — Select **Investigate**, read the capture log and choose **Manual booking**. Propose the correction, simulate approval and recheck the six downstream measures.
- **CR-101 · Index roll** — Check the booked iTraxx series against the execution ticket.
- **CR-271 · Bond total return swap** — Investigate a $100,000 cash difference and record the follow-up needed.

### Controls and coverage

The workstation compares tickets, bookings and confirmations, prioritises breaks by exposure and age, and records investigation notes. It covers single-name CDS, iTraxx and CDX indices, index options, bond total return swaps and index tranches.

Six cases include evidence for a simulated correction. The other 19 exceptions require further investigation. All trades and approvals are fictional. Risk calculations use illustrative assumptions.

<details>
<summary>Run locally and view technical notes</summary>

Open <code>index.html</code> in a browser for the standalone web edition. Export JSON before refreshing to keep your investigation history.

For the Python desktop edition, open the Python file in PyCharm or run the following commands with Python 3.9+ and Tkinter installed.

```bash
python ATLAS_Credit_Derivatives_V3.py
python ATLAS_Credit_Derivatives_V3.py --test
```

Use <code>python3</code> if required. The second command checks the control logic. The JavaScript browser edition runs independently of Python.

The single-name CDS example assumes 40% recovery, 4.5 years of risky duration and a mark of −0.6% of signed cover. The model excludes accrual. Other products use sample risk snapshots. No live trading systems are connected.

</details>
