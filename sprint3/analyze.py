"""Recalculate the distance sensitivity of the five logged PPO policies."""
import csv
import json
import re
from pathlib import Path
from statistics import median

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule

BASE = Path(__file__).resolve().parent
RUNS = ("baseline", "max_iters_500", "box_target_strong", "qpos_strong", "box_target_zero")
LINE = re.compile(r"Эпизод (\d+)/10: reward = ([\d.-]+), захват: (.), успех: (.) .*?до цели = ([\d.]+) м")
LIMITS = (15, 25, 50)


def sheet(book, title, caption, labels, widths):
    ws = book.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "B3"
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(labels))
    ws.cell(1, 1, caption)
    ws.append(labels)
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    for row, color in [(1, "162E48"), (2, "14665C")]:
        ws.row_dimensions[row].height = 36
        for c in ws[row]:
            c.font = Font(name="Calibri", size=14 if row == 1 else 11, bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=color)
            c.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    return ws


def finish(ws):
    ws.auto_filter.ref = f"A2:{ws.cell(ws.max_row, ws.max_column).coordinate}"
    for cells in ws.iter_rows(min_row=3):
        ws.row_dimensions[cells[0].row].height = 24
        for c in cells:
            c.font = Font(name="Calibri", size=11, color="16314A", bold=c.column == 1)
            c.alignment = Alignment(vertical="center", indent=1)
            if c.row % 2:
                c.fill = PatternFill("solid", fgColor="EDF4F7")
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1


def main():
    book = Workbook()
    book.remove(book.active)
    overview = sheet(book, "Наблюдения", "PPO     /     Основная серия     •     seed 42     •     допуск 50 мм",
                     ["Эксперимент", "Изменения в коде", "Команда запуска", "mean_reward", "SR", "Δ награды", "Δ SR, п. п.", "Время", "Поведение"],
                     [24, 42, 42, 16, 11, 14, 14, 14, 36])
    observations = {
        "baseline": (1405, "Робот доставил куб во всех эпизодах. Команда воспроизводит исходный запуск my_first_run."),
        "max_iters_500": (781, "Робот поднял куб во всех эпизодах. На стартах 4 и 8 он промахнулся мимо цели."),
        "box_target_strong": (1454, "Гриппер приблизился к кубу без подъёма."),
        "qpos_strong": (1308, "Рука осталась около стартовой позы."),
        "box_target_zero": (1491, "Робот сдвинул куб по поверхности без подъёма."),
    }
    summary = sheet(book, "Допуски", "01     /     PPO      •      Точность финальной позиции куба",
                    ["Политика", "Награда", "Δ награды", "Захваты", "Медиана, мм", "До 15 мм", "До 25 мм", "SR до 50 мм", "Δ SR, п. п."],
                    [26, 15, 15, 14, 17, 14, 14, 16, 15])
    details = sheet(book, "Эпизоды", "02     /     Исходные замеры      •      10 стартов на политику",
                    ["Политика", "Эпизод", "Награда на оценке", "Захват", "Расстояние, мм", "< 15 мм", "< 25 мм", "Успех из лога"],
                    [26, 13, 22, 12, 20, 14, 14, 18])
    for name in RUNS:
        run = BASE / "logs" / name
        raw = (run / "inference_10.log").read_text(encoding="utf-8")
        rows = LINE.findall(raw)
        assert [int(r[0]) for r in rows] == list(range(1, 11)), name
        with (run / "learning_curve.csv").open(newline="") as stream:
            reward = float(list(csv.DictReader(stream))[-1]["mean_reward"])
        distances = []
        for ep, score, grasp, success, meters in rows:
            mm = round(float(meters) * 1000)
            assert mm not in LIMITS, "Rounding ambiguity at a boundary"
            assert (success == "✔") == (mm < 50)
            distances.append(mm)
            details.append([name, int(ep), float(score), int(grasp == "✔"), mm,
                            int(mm < 15), int(mm < 25), int(success == "✔")])
        shares = [sum(d < lim for d in distances) / len(rows) for lim in LIMITS]
        if name == RUNS[0]:
            base_reward, base_sr = reward, shares[-1]
        meta = run / "experiment.json"
        change = json.loads(meta.read_text(encoding="utf-8"))["change"] if meta.exists() else "—"
        flag = "--max_iters 500 " if name == "max_iters_500" else ""
        command = f"python3 train.py {flag}--exp_name {name}"
        seconds, note = observations[name]
        overview.append([name, change, command, reward, f"{round(shares[-1]*10)}/10",
                         reward-base_reward if name != "baseline" else "—",
                         round((shares[-1]-base_sr)*100) if name != "baseline" else "—",
                         seconds/86400, note])
        summary.append([name, reward, reward - base_reward, sum(r[2] == "✔" for r in rows),
                        median(distances), *shares, round((shares[-1] - base_sr)*100)])
        for c in summary[summary.max_row][1:3]:
            c.number_format = "0.00"
        for c in summary[summary.max_row][5:8]:
            c.number_format = "0%"
        print(name, median(distances), shares)
    for ws in book:
        finish(ws)
    for row in overview.iter_rows(min_row=3):
        overview.row_dimensions[row[0].row].height = 82
        for cell in row:
            cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
        row[3].number_format = row[5].number_format = "0.00"
        row[7].number_format = "[m]:ss"
    summary.conditional_formatting.add("F3:H7", ColorScaleRule(start_type="num", start_value=0,
        start_color="FCE7D8", end_type="num", end_value=1, end_color="85D8BA"))
    book.save(BASE / "precision.xlsx")


if __name__ == "__main__":
    main()
