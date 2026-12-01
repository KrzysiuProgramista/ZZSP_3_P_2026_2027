from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# 1. Load the new Librus CSV export
csv_path = Path("librus_grades_complete.csv")
df_raw = pd.read_csv(csv_path)

# 2. Filter out subjects with no grades in Period 1
df_filtered = df_raw[df_raw['Okres 1 - Oceny bieżące'].notna() & (df_raw['Okres 1 - Oceny bieżące'] != "Brak ocen")].copy()

# 3. Extract and clean individual grades (removing -, +, np, bz, nb, T, brackets)
records = []
for _, row in df_filtered.iterrows():
    subject = row['Przedmiot'].strip()
    raw_str = str(row['Okres 1 - Oceny bieżące'])
    parts = raw_str.split(',')
    for p in parts:
        p_clean = p.strip().replace('[', '').replace(']', '')
        if p_clean in ['1', '2', '3', '4', '5', '6']:
            records.append({
                'subject': subject,
                'grade_raw': p_clean,
                'grade_value': float(p_clean)
            })

df = pd.DataFrame(records)

print("Parsed grades sample:")
print(df.head())

# Task 1 — Subject overview
subject_summary = df.groupby("subject")["grade_value"].agg(
    grade_count="count",
    average="mean",
    median="median",
    minimum="min",
    maximum="max"
).sort_values("average", ascending=False)

print("\nSUBJECT SUMMARY:")
print(subject_summary)

# Build the 2x2 Dashboard
fig, axes = plt.subplots(2, 2, figsize=(13, 9))

# 1) Average grade by subject (Horizontal Bar Chart)
avg_summary = df.groupby("subject")["grade_value"].mean().sort_values()
axes[0, 0].barh(avg_summary.index, avg_summary.values, color='steelblue')
axes[0, 0].set_title("Average Grade by Subject")
axes[0, 0].set_xlabel("Average Grade (1–6 scale)")
axes[0, 0].set_xlim(1, 6)

# 2) Grade frequency (Ordered Bar Chart)
grade_counts = df["grade_value"].value_counts().sort_index()
axes[0, 1].bar(grade_counts.index.astype(str), grade_counts.values, color='seagreen')
axes[0, 1].set_title("Grade Frequency Distribution")
axes[0, 1].set_xlabel("Grade")
axes[0, 1].set_ylabel("Count")

# 3) Grade count per subject
count_summary = df.groupby("subject")["grade_value"].count().sort_values()
axes[1, 0].barh(count_summary.index, count_summary.values, color='darkorange')
axes[1, 0].set_title("Number of Grades per Subject")
axes[1, 0].set_xlabel("Count")
axes[1, 0].set_ylabel("Subject")

# 4) Grade spread / box plot
subjects = [sub for sub, group in df.groupby("subject") if len(group) >= 2]
data_to_plot = [group["grade_value"].dropna() for sub, group in df.groupby("subject") if len(group) >= 2]
if data_to_plot:
    axes[1, 1].boxplot(data_to_plot, vert=False)
    axes[1, 1].set_yticklabels(subjects)
    axes[1, 1].set_title("Grade Consistency (Spread by Subject)")
    axes[1, 1].set_xlabel("Grade Value")
else:
    axes[1, 1].text(0.5, 0.5, "Not enough multi-grade data for boxplot", horizontalalignment='center', verticalalignment='center')

fig.suptitle("My Learning Analytics Dashboard - Semester 1", fontsize=16)
fig.tight_layout(rect=[0, 0, 1, 0.96])

# Save output dashboard
output_path = Path("output/librus/my_academic_dashboard.png")
output_path.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(output_path, dpi=180)
plt.show()
