# SOC Report

## Data profile
- Rows: 720; range: 2026-09-01 00:37:00 to 2026-09-30 21:28:00
- Attack types: 7, countries: 8, assets: 7, unique source IPs: 48
- Missing values: 0; duplicate incident_id: 0

## Key numbers
- Most common attack: Brute Force (170 incidents)
- Highest compromise rate: DDoS (20.0%, blocked 49.5%); overall 9.7%
- Most targeted asset: Web Server (179 incidents, 25% of all)
- Asset with highest compromise share: Web Server (16.8%)
- Emergency events: 49% blocked, 21.8% compromised
- Busiest day: 2026-09-13 (34 incidents); busiest hour: 5:00
- Highest avg severity weekday: Monday (3.23)
- Assets with >= 80 incidents: Database, Employee Laptop, Mail Gateway, API Server, VPN Gateway, Web Server

## Briefing
1. Finding: DDoS has the highest compromise rate (20.0%).
2. Finding: Web Server receives the most incidents (179).
3. Finding: Emergency events are only 49% blocked and 21.8% compromised.
4. Investigate: Web Server + DDoS.
5. Recommendation: auto-block DDoS and Critical/Emergency events; staff peak hours.
6. Limitation: synthetic one-month data; country is metadata, not attribution.
