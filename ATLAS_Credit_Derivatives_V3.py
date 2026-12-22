"""ATLAS | Personal Project by Milen Yadav
Python 3.9+ with Tk. Offline training simulator. Run with --test for checks.
All trades, risk snapshots, approvals and event notices are fictional.
"""
import json
import sys
from collections import Counter
from copy import deepcopy
from datetime import datetime
from pathlib import Path

PRODUCTS = {"Single CDS":100, "iTraxx Main":50, "iTraxx XO":25,
            "CDX IG":40, "CDX HY":25, "Index option":30, "Bond TRS":20, "Tranche":10}

def cds(terms):
    """Linear single-name training scenario. No curves, accrual or discounting."""
    signed=terms["Notional"]*(1 if terms["Protection"]=="Buy" else -1)
    mtm=round(-signed*0.006,2)
    payout=round(signed*0.60,2)
    return {"Signed cover":signed,"Annual coupon":-signed*terms["Coupon bp"]/10000,
            "MTM":mtm,"CS01 (+1bp)":round(signed*4.5/10000,2),
            "Default cash":payout,"Jump P&L":round(payout-mtm,2)}

def measures(product,terms):
    if product=="Single CDS":
        return cds(terms)
    if product.startswith(("iTraxx","CDX")):
        return {"Signed cover":round(terms["Notional"]*terms["Factor"]*
                                      (1 if terms["Protection"]=="Buy" else -1),2)}
    return {}

TRACE={
  1:("Manual booking","Manual capture log shows 100m entered. Desk D01 and ticket agree on 10m."),
  2:("Mapping error","Import log maps SELL to Buy. Desk D02 confirms Sell."),
  8:("Manual booking","Operator amended maturity to 2032 without a new ticket. D08 confirms 2031."),
  101:("Stale default","Roll log retained previous series 44. Desk R01 confirms 45."),
  241:("Mapping error","Option code PAY mapped to Receiver. Desk O41 confirms Payer."),
  291:("Stale default","Template retained first-loss layer. Desk L91 confirms 3–7%.")
}
CAUSES=["Manual booking","Mapping error","Stale default","Feed failure","Confirmation dispute",
        "Lifecycle processing","Cash investigation","Duplicate record","Under review"]

def priority(r,minutes=0):
    if r["status"] in ("Matched","Resolved"): return "Clear","No open exception"
    if r["status"]=="Recheck" and not compare(r):
        return r["severity"],"Pending final verification"
    t,b=r["ticket"],r["booking"]
    for k in ("Protection","Series","Layer","Option"):
        if t.get(k)!=b.get(k):return "Critical",k+" mismatch"
    if abs(t["Notional"]-b["Notional"])>5000000:return "Critical","Notional gap above 5m"
    for k,v in r["control"].items():
        w=r["feed"].get(k)
        if w is None:return "Critical","Missing "+k
        if w!=v and (k in ("New index trades","Live options") or abs(w-v)>=500000):
            return "Critical",k+" mismatch (lifecycle or gap ≥500k)"
    if r["deadline"] is not None and r["deadline"]-minutes<=15:
        return "Critical","Cash cut-off within 15 minutes or overdue"
    if minutes+r["age"]>=180:return "Critical","Outstanding for at least 180 minutes"
    return "High","Unresolved discrepancy"

def compare(r):
    issues = []
    if not r["confirmation"]:
        issues.append("Missing confirmation")
    for source, target in [("ticket","booking"),("ticket","confirmation"),
                           ("control","feed")]:
        if not r[target]:
            if target!="confirmation": issues.append("Missing "+target)
            continue
        for field, value in r[source].items():
            if r[target].get(field) != value:
                issues.append(field + " / " + target)
    return issues

def make_trade(product, i):
    n = (10, 5, 20, 25)[i%4]*1000000
    sign = 1 if i%2==0 else -1
    ccy = "EUR" if product.startswith("iTraxx") else "USD"
    t = {"Counterparty":"Bank "+"ABC"[i%3], "Currency":ccy, "Notional":n,
         "Maturity":"2031-06-20", "Protection":"Buy" if sign==1 else "Sell",
         "Coupon bp":500 if product in ("CDX HY","iTraxx XO") else 100}
    if product=="Single CDS":
        t.update(Entity=["Cedar Rail","Orion Air","Juniper Auto","Vale Energy"][i%4],
                 Seniority="Senior", Upfront=0)
    elif product=="Bond TRS":
        del t["Protection"], t["Coupon bp"]
        t.update(Bond=f"DEMO-BOND-{i+1:02}", Return="Receive", Reset="2027-03-22",
                 **{"Financing bp":480})
    else:
        t.update(Index="CDX IG" if product in ("Tranche","Index option") else product,
                 Series=45, Version=1, Factor=1.0)
        if product=="Index option":
            del t["Protection"]
            t.update(Option="Payer", Side="Long", Expiry="2027-03-17",
                     **{"Strike bp":100,"Premium":n//100})
        if product=="Tranche":
            t.update(Layer="3–7%")
    # Synthetic risk records supplied as inputs, not pricing model outputs.
    x={"MTM":(i%9-4)*15000,"CS01":sign*(1100+i*20),"JTD":sign*(90000+i*500)}
    if product not in ("Bond TRS","Index option","Tranche"):
        x["Signed cover"]=n*sign
    return t,{} if product=="Single CDS" else x

def portfolio():
    rows=[]
    for product,count in PRODUCTS.items():
        for i in range(count):
            t,x=make_trade(product,i)
            key=len(rows)+1
            hint="No additional event notice."
            cause="None"
            if key==7:
                t["Entity"]="Harbour Steel"
                t["Notional"]=10000000
                x["Signed cover"]=10000000
                x["Event cash"]=t["Notional"]*60//100
                hint="CE07 confirmed. Gross cash = bought notional × (1 − 40% auction price). Accrual excluded. Risk snapshot is pre-event."
            if key==6:
                t["Upfront"]=75000
                x["Upfront due"]=75000
                hint="Upfront receivable today. Check cash ledger and settlement status."
            if key==9:
                x["Collateral"]=500000
                hint="Standalone collateral set C09. Compare call against receipt. Check valuation and transfer status."
            if key==10:
                t["Counterparty"]="Bank D"
                hint="Novation N10 effective today. Signed consent names Bank D."
            if key==11:
                x["Active copies"]=0
                hint="Compression C11. Historical terms shown. Check active position count after termination. Risk snapshot pre-event."
            if key==12:
                t["Entity"]="Vale Successor"
                hint="Succession notice S12 names Vale Successor. Verify legal reference data."
            if key==13:
                t["Notional"]=6000000
                x["Signed cover"]=6000000
                hint="Partial termination notice T13. Original 10m less 4m leaves 6m."
            if key==14:
                x["Active copies"]=1
                hint="One ticket. Check for duplicated feed records before requesting removal."
            if key==15:
                x["Premium cash"]=-t["Notional"]*t["Coupon bp"]*90//3600000
                hint="Buyer pays coupon. Example 90-day period, ACT/360. Check cash sign and day count."
            if key==102:
                t.update(Factor=.99,Version=2)
                x["Signed cover"]=-4950000
                hint="Index notice I02. Remaining factor 99%. Check version and effective notional."
            if key in (242,243):
                t["Expiry"]="2026-12-18"
                x["Live options"]=0
                x["New index trades"]=1 if key==242 else 0
                hint="Exercise notice E42. Expect one index trade." if key==242 else "Expired unexercised. Check stale risk position."
                hint+=" Risk measures shown are pre-expiry."
            if key==271:
                x["Reset cash"]=200000+100000-120000
                hint="TRS reset. Price gain 200,000 + coupon 100,000 − financing 120,000 (10m × 4.8% × 90/360)."
            b,c,y=deepcopy(t),deepcopy(t),deepcopy(x)
            # Inject errors into separate copies. The ticket remains unchanged.
            if key==1:
                b["Notional"]=100000000
                y["Signed cover"]=100000000
                hint="Desk D01 confirms 10m. Check premium magnitude and downstream risk."
            if key==2:
                b["Protection"]="Buy"
                y["Signed cover"]=5000000
                hint="Desk D02 confirms protection sold. Direction changes the sign of credit exposure."
            if key==3: c["Coupon bp"]=500
            if key==4: c={}
            if key==5: hint="Check risk feed delivery and replay status."
            if key==6: y["Upfront due"]=0
            if key==7: y["Event cash"]=5200000
            if key==8: b["Maturity"]="2032-06-20"
            if key==9: y["Collateral"]=300000
            if key==10: b["Counterparty"]="Bank A"
            if key==11: y["Active copies"]=1
            if key==12: b["Entity"]="Vale Energy"
            if key==13: b["Notional"]=10000000
            if key==14: y["Active copies"]=2
            if key==15: y["Premium cash"]=0
            if key==101:
                b["Series"]=44
                hint="Roll ticket R01 specifies series 45. Check index constituents and maturity before correcting."
            if key==102: b["Factor"]=1.0
            if key==151: y["CS01"]=-x["CS01"]
            if key==176: y["MTM"]+=250000
            if key==216: y["JTD"]+=800000
            if key==241:
                b["Option"]="Receiver"
                hint="Desk O41 confirms long payer. Check spread exposure and option sensitivities."
            if key==242: y["New index trades"]=0
            if key==243: y["Live options"]=1
            if key==271: y["Reset cash"]=80000
            if key==291:
                b["Layer"]="0–3%"
                hint="Term sheet L91 confirms 3–7%. Check attachment and detachment points."
            x.update(measures(product,t))
            y.update(measures(product,b))
            if key==5:y["Signed cover"]=None
            r=dict(id=f"CR-{key:03}",product=product,ticket=t,booking=b,confirmation=c,
                   control=x,feed=y,hint=hint,history=[],age=15+(key*13)%180)
            errors=compare(r)
            trace=TRACE.get(key,("", "No verified cause. Request further evidence." if errors else "No discrepancy."))
            r.update(initial=errors,eligible=bool(trace[0]),category=("Booking" if b!=t else "Confirmation" if c!=t else "Feed or cash") if errors else "None",
                     trace=trace[1],verified=trace[0],cause="",reviewed=False,
                     deadline=30 if key in (6,7,15,271) else None,
                     status="Open" if errors else "Matched")
            r["severity"],r["reason"]=priority(r)
            r["start"]=deepcopy(dict(booking=b,feed=y))
            rows.append(r)
    return rows

def record(r,msg):
    r["history"].append(datetime.now().isoformat(timespec="seconds")+"  "+msg)

def advance(r):
    s=r["status"]
    if s in ("Matched","Resolved","Awaiting reply"):
        return
    if s in ("Open","Escalated"):
        new="Investigating"
    elif s=="Investigating":
        if not r["reviewed"] or not r["cause"]:
            return
        if r["eligible"] and r["cause"]!=r["verified"]:
            record(r,"Cause does not match capture log. Check evidence.")
            return
        new="Proposed" if r["eligible"] else "Awaiting reply"
    elif s=="Proposed":
        if not r["eligible"] or r["ticket"]!=r["confirmation"]:
            return
        new="Approved"
        record(r,"Simulated independent checker accepted documented terms.")
    elif s=="Approved":
        if not r["eligible"] or r["ticket"]!=r["confirmation"]:
            return
        r["booking"]=deepcopy(r["ticket"])
        r["feed"].update(measures(r["product"],r["booking"]))
        record(r,"Simulated booking updated and linked measures refreshed.")
        new="Recheck"
    elif s=="Recheck":
        if compare(r):
            record(r,"Recheck failed. Keep open.")
            return
        new="Resolved"
    else:
        return
    r["status"]=new
    if new=="Resolved":r["severity"],r["reason"]=priority(r)
    record(r,new)

def display(v):
    if v is None: return "Missing"
    if isinstance(v,(int,float)): return f"{v:,.2f}".rstrip("0").rstrip(".")
    return str(v)

def detail(r):
    t,b,c=r["ticket"],r["booking"],r["confirmation"]
    lines=[r["id"]+"   /   "+r["product"]+"   /   "+r["status"],
           "  •  ".join(compare(r)) or "All tested fields agree","",
           f"{'FIELD':16}{'TICKET':17}{'BOOK':17}CONFIRM"]
    for k,v in t.items():
        flag="!" if v!=b.get(k) or v!=c.get(k) else " "
        lines.append(f"{flag}{k:15}{display(v):17}{display(b.get(k)):17}{display(c.get(k))}")
    lines+=["",f"{'CONTROL':16}{'EXPECTED':17}{'FEED':17}FEED − EXPECTED"]
    for k,v in r["control"].items():
        w=r["feed"].get(k)
        lines.append(f"{'!' if v!=w else ' '}{k:15}{display(v):17}{display(w):17}{display(w-v) if w is not None else '—'}")
    if r["product"]=="Single CDS":
        lines+=["","CDS demo • MTM = −0.6% of signed cover • 40% recovery",
                "CS01 = signed cover × 4.5y × 1bp. No accrual.",
                "Jump P&L = default cash less MTM.",
                "Annual coupon gap (absolute) "+display(abs(cds(t)["Annual coupon"]-cds(b)["Annual coupon"]))]
    else:
        lines+=["","Risk marks are sample inputs. Revaluation outside scope."]
    lines+=["",r["severity"]+"  /  "+r["reason"],"Cause: "+(r["cause"] or "Unassigned")]
    lines+=["","EVIDENCE / NEXT CHECK",r["hint"]]
    if r["initial"] and not r["eligible"]:
        lines.append("External review required. No automatic amendment.")
    lines+=["","HISTORY"]+r["history"]
    if r["status"] in ("Recheck","Resolved"):
        lines+=["Original breaks: "+", ".join(r["initial"])]
    return "\n".join(lines)

def evidence(r):
    out=["SIMULATED RECORDS   /   "+r["id"],r["hint"],r["trace"]]
    for name,source in [("EXECUTION TICKET",r["ticket"]),("ORIGINAL BOOKING",r["start"]["booking"]),
                        ("CONFIRMATION • desk perspective",r["confirmation"])]:
        out.extend(["",name]+[f"{k:20} {display(v)}" for k,v in source.items()])
        if not source:out.append("Outstanding")
    return "\n".join(out+["","AMENDMENT AND REVIEW LOG"]+r["history"])

def changes(r):
    lines=[r["id"]+"   /   "+r["status"],"","Booking changes relative to the ticket"]
    for k,v in r["ticket"].items():
        old=r["start"]["booking"][k]
        if old!=v:
            lines.append(f"{k}: {display(old)} → {display(r['booking'][k])}   Expected {display(v)}")
    lines+=["","Signed discrepancies • feed less expected",f"{'CONTROL':19}{'ORIGINAL GAP':19}CURRENT GAP"]
    for k,v in r["control"].items():
        a,b=r["start"]["feed"].get(k),r["feed"].get(k)
        lines.append(f"{k:19}{display(None if a is None else a-v):19}{display(None if b is None else b-v)}")
    return "\n".join(lines+["","Original: "+(", ".join(r["initial"]) or "Matched"),
                "Current: "+(", ".join(compare(r)) or "Checks agree"),""]+r["history"])

def app():
    import tkinter as tk
    from tkinter import ttk, simpledialog, filedialog, messagebox
    root=tk.Tk()
    root.title("ATLAS | Credit derivatives V3")
    root.geometry(f"{min(1420,root.winfo_screenwidth()-32)}x{min(850,root.winfo_screenheight()-100)}")
    bg,panel,fg,mint="#0d1824","#172838","#e6eef7","#62dfc6"
    root.configure(bg=bg)
    rows=portfolio()
    lookup={r["id"]:r for r in rows}
    style=ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview",background=panel,fieldbackground=panel,foreground=fg,rowheight=27)
    style.configure("Treeview.Heading",background="#27445a",foreground=fg)
    style.map("Treeview",background=[("selected","#345a76")])
    def label(text,size=11,color=mint):
        w=tk.Label(root,text=text,font=("Consolas",size,"bold"),bg=bg,fg=color,anchor="w")
        w.pack(fill="x",padx=14,pady=2)
        return w
    label("Personal Project by Milen Yadav")
    label("ATLAS  /  CREDIT DERIVATIVES     •     TRADE SUPPORT   V3",18,fg)
    stats=label("")
    bar=tk.Frame(root,bg=bg)
    bar.pack(fill="x",padx=14,pady=5)
    search=tk.StringVar()
    tk.Label(bar,text="Find trade",bg=bg,fg=fg).pack(side="left")
    ttk.Entry(bar,textvariable=search,width=20).pack(side="left",padx=6)
    def dropdown(values):
        w=ttk.Combobox(bar,values=values,state="readonly",width=17)
        w.current(0)
        w.pack(side="left",padx=3)
        w.bind("<<ComboboxSelected>>",lambda e:refresh())
        return w
    prod=dropdown(["All products"]+list(PRODUCTS))
    state=dropdown(["All trades","Outstanding","Critical","Resolved","Escalated","Awaiting reply","Matched"])
    clock=[0]
    def popup(title,body):
        win=tk.Toplevel(root)
        win.title(title)
        win.geometry("720x510")
        out=tk.Text(win,bg=panel,fg=fg,font=("Consolas",11),wrap="word",padx=15,pady=12)
        scroll=ttk.Scrollbar(win,command=out.yview)
        scroll.pack(side="right",fill="y")
        out.configure(yscrollcommand=scroll.set)
        out.pack(fill="both",expand=True)
        out.insert("1.0",body)
        out.configure(state="disabled")
    def review():
        r=current()
        if not r:return
        if not r["reviewed"]:
            r["reviewed"]=True
            record(r,"Evidence opened")
        popup("Evidence",evidence(r))
        show()
    def choose(event):
        r=current()
        if r and r["status"] in ("Investigating","Awaiting reply"):
            r["cause"]=cause.get()
            record(r,"Cause selection: "+cause.get())
            show()
    ttk.Button(bar,text="Review evidence",command=review).pack(side="left",padx=4)
    ttk.Button(bar,text="Before / after",command=lambda:current() and popup("Reconciliation",changes(current()))).pack(side="left")
    cause=ttk.Combobox(bar,width=21,values=CAUSES,state="disabled")
    cause.pack(side="left",padx=6)
    cause.bind("<<ComboboxSelected>>",choose)
    pane=tk.PanedWindow(root,bg=bg,sashwidth=8,height=350)
    left=tk.Frame(pane)
    pane.add(left,width=min(620,int(root.winfo_screenwidth()*0.46)))
    cols={"ID":65,"Product":95,"CCY":44,"Booked":90,"Break":105,"Age":50,"Status":100}
    tree=ttk.Treeview(left,columns=list(cols),show="headings",selectmode="browse")
    for k,width in cols.items():
        tree.heading(k,text=k)
        tree.column(k,width=width,minwidth=34)
    for tag,color in [("Critical","#ff928a"),("High","#ffcc80"),("Clear",mint)]:
        tree.tag_configure(tag,foreground=color)
    scroll=ttk.Scrollbar(left,command=tree.yview)
    scroll.pack(side="right",fill="y")
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(fill="both",expand=True)
    right=tk.Frame(pane)
    pane.add(right)
    box=tk.Text(right,font=("Consolas",10),bg=panel,fg=fg,padx=10,pady=10,wrap="word",width=70)
    sb=ttk.Scrollbar(right,command=box.yview)
    sb.pack(side="right",fill="y")
    box.configure(yscrollcommand=sb.set)
    box.pack(fill="both",expand=True)
    box.tag_configure("bad",foreground="#ffac91")
    actions=tk.Frame(root,bg=bg)
    actions.pack(side="bottom",fill="x",padx=12,pady=6)
    def current():
        return lookup[tree.selection()[0]] if tree.selection() else None
    def show(event=None):
        r=current()
        box.configure(state="normal")
        box.delete("1.0","end")
        for line in (detail(r) if r else "No matching trades").splitlines():
            box.insert("end",line+"\n","bad" if line.startswith("!") else "normal")
        if r and r["deadline"] is not None:
            box.insert("end",f'Cash cut-off in {r["deadline"]-clock[0]} min (negative = overdue)')
        box.configure(state="disabled")
        box.yview_moveto(0)
        cause.set((r["cause"] or "Select root cause") if r else "")
        cause.configure(state="readonly" if r and r["status"] in ("Investigating","Awaiting reply") else "disabled")
        names={"Open":"Investigate","Escalated":"Investigate","Investigating":"Propose fix" if r and r["eligible"] else "Request review",
               "Proposed":"Simulate approval","Approved":"Apply fix","Recheck":"Recheck and close"}
        s=r["status"] if r else ""
        go.configure(text=names.get(s,"No action"),state="normal" if s in names else "disabled")
    def refresh(*args):
        for r in rows:
            r["severity"],r["reason"]=priority(r,clock[0])
        old=current()
        oldid=old["id"] if old else ""
        tree.delete(*tree.get_children())
        active=[r for r in rows if r["status"] not in ("Matched","Resolved")]
        total=sum(bool(r["initial"]) for r in rows)
        crit=sum(r["severity"]=="Critical" for r in active)
        stats.config(text=f"300 trades    {300-total} matched    {len(active)} outstanding    {crit} critical    {total-len(active)} resolved ({(total-len(active))/total:.0%})    +{clock[0]} min")
        for r in rows:
            s=r["status"]
            pending=s not in ("Matched","Resolved")
            f=state.get()
            if prod.current() and prod.get()!=r["product"]:continue
            if f not in ("All trades",s) and not (pending and f in ("Outstanding",r["severity"])):continue
            if search.get().lower() not in str([r["id"],r["product"],r["ticket"],r["initial"]]).lower():continue
            b=r["booking"]
            issue=(compare(r) or ["Recheck" if pending else "Clear"])[0].split(" /")[0]
            tree.insert("","end",iid=r["id"],values=(r["id"],r["product"],b["Currency"],display(b["Notional"]),issue,
                        str(r["age"]+clock[0])+"m" if pending else "—",s),tags=(r["severity"] if pending else "Clear",))
        ids=tree.get_children()
        if ids:
            chosen=oldid if oldid in ids else ids[0]
            tree.selection_set(chosen)
            tree.see(chosen)
        show()
    def step():
        r=current()
        if not r:return
        if r["status"]=="Investigating":
            if not r["reviewed"]:return review()
            if not r["cause"] or (r["eligible"] and r["cause"]!=r["verified"]):
                return messagebox.showinfo("Evidence check","Select a root cause consistent with the simulated log. Use Under review if unknown.")
        advance(r)
        if r["status"]=="Resolved":
            popup("Verified • "+r["id"],changes(r))
        refresh()
    def note(escalate=False):
        r=current()
        if not r or r["status"] in ("Matched","Resolved"):return
        msg=simpledialog.askstring("Internal simulation","Owner, supporting evidence and next check time")
        if msg and msg.strip():
            record(r,("Escalated: " if escalate else "Note: ")+msg)
            if escalate and r["status"] in ("Open","Investigating"):r["status"]="Escalated"
            refresh()
    def tick():
        clock[0]+=15
        refresh()
    def export():
        name=filedialog.asksaveasfilename(defaultextension=".json",initialfile="ATLAS_V3_session.json")
        if name:
            Path(name).write_text(json.dumps(dict(minutes=clock[0],trades=rows),indent=2),encoding="utf-8")
    def report():
        causes=Counter(r["cause"] for r in rows if r["cause"])
        counts=Counter(r["category"] for r in rows if r["initial"])
        fields=Counter(k for r in rows for k in r["initial"])
        messagebox.showinfo("Initial exceptions","Recorded causes\n"+str(dict(causes))+"\n\nTrade counts by source\n"+str(dict(counts))+"\n\nRecurring checks\n"+"\n".join(f"{k}: {v}" for k,v in fields.items() if v>1))
    def button(name,fn,color="#294963"):
        w=tk.Button(actions,text=name,command=fn,bg=color,fg="white",padx=10,pady=6,relief="flat")
        w.pack(side="left",padx=3)
        return w
    go=button("Investigate",step,"#126652")
    button("Escalate",lambda:note(True),"#913f49")
    button("Add note",note)
    button("+15 min",tick)
    button("Break analysis",report)
    button("Export session",export)
    label("SIMULATION   •   Synthetic feeds & approvals   •   Red = critical   •   Export before closing",10).pack_configure(side="bottom")
    pane.pack(fill="both",expand=True,padx=12)
    tree.bind("<<TreeviewSelect>>",show)
    search.trace_add("write",refresh)
    refresh()
    root.mainloop()

def test():
    rows=portfolio()
    assert len(rows)==300 and len({r["id"] for r in rows})==300
    assert len([r for r in rows if r["initial"]])==25
    first=deepcopy(rows[0])
    assert first["feed"]["MTM"]==-600000 and first["feed"]["CS01 (+1bp)"]==45000
    assert first["control"]["Jump P&L"]==6060000
    assert priority(rows[5],15)[0]=="Critical"
    advance(first)
    advance(first)
    assert first["status"]=="Investigating"
    first.update(reviewed=True,cause="Manual booking")
    for _ in range(3):advance(first)
    first["feed"]["MTM"]=0
    advance(first)
    assert first["status"]=="Recheck"
    assert "900,000" in detail(rows[0]) and "-800,000" in detail(rows[6])
    for r in rows:
        detail(r); evidence(r); changes(r)
        r.update(reviewed=True,cause=r["verified"] or "Under review")
        for _ in range(5):advance(r)
        assert r["status"]==("Resolved" if r["eligible"] else "Awaiting reply" if r["initial"] else "Matched")
        assert bool(compare(r))==(r["status"]=="Awaiting reply")
        changes(r); detail(r)
    print(Counter(r["status"] for r in rows))

if __name__=="__main__":
    test() if "--test" in sys.argv else app()
