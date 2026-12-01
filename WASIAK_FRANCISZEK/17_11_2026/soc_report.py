"""soc_report.py - one-click SOC analysis.
Usage: python soc_report.py [soc_incidents.csv]
Creates soc_output/ with CSV tables, a chart and report.md. Needs: pandas, matplotlib.
"""
import sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("soc_incidents.csv")
OUT = Path("soc_output")
OUT.mkdir(exist_ok=True)


def load(path):
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["event_date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    df["weekday"] = df["timestamp"].dt.day_name()
    df["is_crit"] = df["severity"].isin(["Critical", "Emergency"])
    return df


def attack_summary(df):
    return (df.groupby("attack_type").agg(
        incidents=("incident_id", "count"),
        unique_source_ips=("source_ip", "nunique"),
        avg_response_min=("response_time_min", "mean"),
        median_response_min=("response_time_min", "median"),
        p90_response_min=("response_time_min", lambda s: s.quantile(0.9)),
        blocked_rate=("blocked", "mean"),
        compromise_rate=("compromised", "mean"))
        .sort_values("incidents", ascending=False).reset_index())


def add_group_context(df):
    out = df.copy()
    g = out.groupby("attack_type")
    out["attack_avg_response"] = g["response_time_min"].transform("mean")
    out["response_vs_attack_avg"] = out["response_time_min"] - out["attack_avg_response"]
    out["above_attack_avg_severity"] = out["severity_score"] > g["severity_score"].transform("mean")
    return out  # transform keeps input shape; agg returns one row per group


def soc_dashboard(df):
    if df.empty:
        raise ValueError("Empty DataFrame: nothing to analyse")
    d = df.copy()
    return {
        "by_attack": attack_summary(d),
        "by_country": d.groupby("source_country").agg(
            incidents=("incident_id", "count"), critical_emergency=("is_crit", "sum"),
            unique_assets=("target_asset", "nunique"), blocked_rate=("blocked", "mean"))
            .sort_values("incidents", ascending=False).reset_index(),
        "by_asset": d.groupby("target_asset").agg(
            incidents=("incident_id", "count"), critical_emergency=("is_crit", "sum"),
            compromised_count=("compromised", "sum"), avg_severity_score=("severity_score", "mean"),
            avg_response_min=("response_time_min", "mean"))
            .sort_values("incidents", ascending=False).reset_index(),
        "by_hour": d.groupby("hour").agg(
            incidents=("incident_id", "count"), avg_severity_score=("severity_score", "mean"),
            avg_response_min=("response_time_min", "mean")).sort_index().reset_index(),
        "top_sources": d.groupby("source_ip").agg(
            incidents=("incident_id", "count"), unique_targets=("target_asset", "nunique"),
            compromised_incidents=("compromised", "sum"))
            .sort_values(["incidents", "source_ip"], ascending=[False, True]).head(5).reset_index(),
        "daily_trend": d.groupby("event_date").agg(
            incidents=("incident_id", "count"), compromised_count=("compromised", "sum"))
            .sort_index().reset_index(),
        "by_severity": d.groupby("severity").agg(
            incidents=("incident_id", "count"), blocked_rate=("blocked", "mean"),
            compromise_rate=("compromised", "mean"))
            .reindex(["Low", "Medium", "High", "Critical", "Emergency"]).reset_index(),
        "by_attack_and_asset": d.groupby(["attack_type", "target_asset"]).agg(
            incidents=("incident_id", "count"), blocked_rate=("blocked", "mean"),
            compromise_rate=("compromised", "mean")).reset_index(),
        "country_attack_top2": (d.groupby(["source_country", "attack_type"]).size()
            .reset_index(name="incidents")
            .assign(rank=lambda x: x.groupby("source_country")["incidents"].rank(method="first", ascending=False))
            .query("rank <= 2").sort_values(["source_country", "rank"])),
    }


def main():
    df = load(CSV)
    before = df.copy()
    t = soc_dashboard(df)
    assert df.equals(before), "input was mutated"
    enriched = add_group_context(df)
    enriched.to_csv(OUT / "enriched_incidents.csv", index=False)
    for name, table in t.items():
        table.to_csv(OUT / f"{name}.csv", index=False)

    big = df.groupby("target_asset").filter(lambda g: len(g) >= 80)["target_asset"].unique()
    A, S_, H, D = t["by_attack"], t["by_severity"], t["by_hour"], t["daily_trend"]
    risky = A.sort_values("compromise_rate", ascending=False).iloc[0]
    top_asset = t["by_asset"].iloc[0]
    worst_asset = t["by_asset"].assign(r=lambda x: x.compromised_count / x.incidents).sort_values("r").iloc[-1]
    emerg = S_[S_.severity == "Emergency"].iloc[0]
    busiest = D.loc[D.incidents.idxmax()]
    wk = df.groupby("weekday")["severity_score"].mean()

    fig, ax = plt.subplots(figsize=(8, 4))
    s = A.sort_values("compromise_rate")
    ax.barh(s["attack_type"], s["compromise_rate"] * 100, color="#c0392b")
    ax.set_xlabel("Compromise rate (%)"); ax.set_title("Compromise rate by attack type")
    plt.tight_layout(); plt.savefig(OUT / "compromise_by_attack.png", dpi=150); plt.close()

    report = f"""# SOC Report

## Data profile
- Rows: {len(df)}; range: {df.timestamp.min()} to {df.timestamp.max()}
- Attack types: {df.attack_type.nunique()}, countries: {df.source_country.nunique()}, assets: {df.target_asset.nunique()}, unique source IPs: {df.source_ip.nunique()}
- Missing values: {int(df.isna().sum().sum())}; duplicate incident_id: {int(df.incident_id.duplicated().sum())}

## Key numbers
- Most common attack: {A.iloc[0].attack_type} ({A.iloc[0].incidents} incidents)
- Highest compromise rate: {risky.attack_type} ({risky.compromise_rate:.1%}, blocked {risky.blocked_rate:.1%}); overall {df.compromised.mean():.1%}
- Most targeted asset: {top_asset.target_asset} ({top_asset.incidents} incidents, {top_asset.incidents/len(df):.0%} of all)
- Asset with highest compromise share: {worst_asset.target_asset} ({worst_asset.r:.1%})
- Emergency events: {emerg.blocked_rate:.0%} blocked, {emerg.compromise_rate:.1%} compromised
- Busiest day: {busiest.event_date} ({busiest.incidents} incidents); busiest hour: {int(H.loc[H.incidents.idxmax()].hour)}:00
- Highest avg severity weekday: {wk.idxmax()} ({wk.max():.2f})
- Assets with >= 80 incidents: {", ".join(big)}

## Briefing
1. Finding: {risky.attack_type} has the highest compromise rate ({risky.compromise_rate:.1%}).
2. Finding: {top_asset.target_asset} receives the most incidents ({top_asset.incidents}).
3. Finding: Emergency events are only {emerg.blocked_rate:.0%} blocked and {emerg.compromise_rate:.1%} compromised.
4. Investigate: {worst_asset.target_asset} + {risky.attack_type}.
5. Recommendation: auto-block {risky.attack_type} and Critical/Emergency events; staff peak hours.
6. Limitation: synthetic one-month data; country is metadata, not attribution.
"""
    (OUT / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved all tables, chart and report.md to {OUT.resolve()}")


if __name__ == "__main__":
    main()
