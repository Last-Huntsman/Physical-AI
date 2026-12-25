"""Derive the empirical completion curve from the recorded first successes."""
import csv
from collections import Counter
import json
from pathlib import Path
from statistics import median

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "logs" / "lesson6"
POLICIES = ("bc_1k", "bc_10k", "rl_expert")


def main():
    with (DATA / "episodes.csv").open(encoding="utf-8-sig", newline="") as stream:
        episodes = list(csv.DictReader(stream, delimiter=";"))
    assert len(episodes) == len({row["episode_seed"] for row in episodes}) == 50
    models = json.loads((DATA / "metrics.json").read_text())["models"]
    book = Workbook()
    report = book.active
    report.title = "Время до успеха"
    report.append(["Политика", "≤ 50", "≤ 100", "≤ 200", "≤ 600", "Медиана успехов, шаги", "Таймауты"])
    cdf = book.create_sheet("Доля доставок")
    cdf.append(["Шаг", *POLICIES])
    times = {}
    for model in POLICIES:
        observed = Counter(row[model] for row in episodes)
        assert observed == Counter(models[model]["counts"])
        assert all(1 <= int(r[model+"_steps"]) <= 600 and
                   (r[model] == "success" or int(r[model+"_steps"]) == 600) for r in episodes)
        t = [int(r[model+"_steps"]) for r in episodes if r[model] == "success"]
        times[model] = t
        hits = [sum(step <= limit for step in t) for limit in (50, 100, 200, 600)]
        report.append([model, *hits, median(t) if t else None, len(episodes)-len(t)])
        print(model, hits)
    for limit in range(601):
        cdf.append([limit, *(sum(t <= limit for t in times[m])/len(episodes) for m in POLICIES)])
        for c in cdf[cdf.max_row][1:]:
            c.number_format = "0%"
    for ws, widths in [(report, [21, 12, 12, 12, 12, 30, 16]), (cdf, [14, 18, 18, 18])]:
        ws.freeze_panes = "B2"
        ws.sheet_view.showGridLines = False
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws:
            header = row[0].row == 1
            ws.row_dimensions[row[0].row].height = 32 if header else 23
            for c in row:
                color = "263755" if header else ("ECF1F8" if c.row % 2 == 0 else "FFFFFF")
                c.fill = PatternFill("solid", fgColor=color)
                c.font = Font(name="Calibri", bold=header or c.column == 1,
                              color="FFFFFF" if header else "263755", size=11)
                c.alignment = Alignment(vertical="center", horizontal="center")
    chart = LineChart()
    chart.title = "Успех к заданному шагу  /  по 50 стартов"
    chart.add_data(Reference(cdf, min_col=2, max_col=4, min_row=1, max_row=602), titles_from_data=True)
    chart.set_categories(Reference(cdf, min_col=1, min_row=2, max_row=602))
    chart.y_axis.scaling.min, chart.y_axis.scaling.max = 0, 1
    chart.y_axis.numFmt = "0%"
    chart.x_axis.tickLblSkip = 50
    chart.x_axis.title = "Лимит шагов"
    chart.legend.position = "b"
    chart.width, chart.height = 21, 11
    for series, color in zip(chart.series, ["D36A28", "006F77", "485DB2"]):
        series.graphicalProperties.line.solidFill = color
        series.smooth = False
    report.add_chart(chart, "A7")
    report["A30"] = "В таблице указано число успехов из 50. Медиана рассчитана только по успешным эпизодам."
    report["A31"] = "Источник — logs/lesson6/episodes.csv. Повторных запусков для каждого лимита не требуется."
    book.save(ROOT / "deadlines.xlsx")


if __name__ == "__main__":
    main()
