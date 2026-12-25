"""One workbook per sprint. Can be run from the ZIP root without Docker."""
import csv
from pathlib import Path
from statistics import median

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]


def add(book, title, labels, widths, data, accent, binary=False):
    ws = book.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "B2"
    ws.append(labels)
    for row in data:
        ws.append(row)
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    for row in ws:
        heading = row[0].row == 1
        ws.row_dimensions[row[0].row].height = 38 if heading else 22
        for c in row:
            bg = accent if heading else ("EFF4F9" if c.row % 2 == 0 else "FFFFFF")
            if binary and c.column > 1 and not heading:
                bg = "C3EBD9" if c.value else "FCE1CF"
            c.fill = PatternFill("solid", fgColor=bg)
            c.font = Font(name="Calibri", size=11, bold=heading or c.column==1,
                          color="FFFFFF" if heading else "173044")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if isinstance(c.value,float):
                c.number_format = "0.00"
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    return ws


def matches(table, a, b):
    return [sum(int(u["success"]) == x and int(v["success"]) == y
                for u,v in zip(table[a],table[b],strict=True))
            for x,y in [(1,1),(1,0),(0,1),(0,0)]]


def build(sprint, folder, keys, pairs, trials, accent):
    path = ROOT / sprint
    table = {}
    detail, stats = [], []
    for key in keys:
        with (path / folder / (key+".csv")).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows)==trials and len({row["seed"] for row in rows})==trials
        table[key] = rows
        for row in rows:
            outcome = int(row["success"])
            if sprint=="sprint3":
                why = "Успех" if outcome else ("Подъём без доставки" if int(row["lift"]) else "Без подъёма")
            else:
                why = {"success":"Успех","cube not lifted":"Без подъёма",
                       "cube dropped after lift":"Падение","target not reached":"Вне цели"}[row["result"]]
            detail.append([key,int(row["trial"]),int(row["seed"]),outcome,int(row["steps"]),
                           1000*float(row["end_distance_m"]),why])
        wins = [int(r["steps"]) for r in rows if int(r["success"])]
        stat = [key,len(wins),trials,len(wins)/trials,
                median(1000*float(r["end_distance_m"]) for r in rows)]
        stat.append(sum(int(r["lift"]) for r in rows) if sprint=="sprint3"
                    else (median(wins) if wins else None))
        stats.append(stat)
    matrix = []
    for i in range(trials):
        same = {(r[i]["seed"],r[i]["initial_state_sha256"],r[i].get("initial_frame_sha256"))
                for r in table.values()}
        assert len(same)==1
        matrix.append([int(table[keys[0]][i]["seed"]),*[int(table[k][i]["success"]) for k in keys]])
    book = Workbook()
    book.remove(book.active)
    head = "Подъёмов" if sprint=="sprint3" else "Шаги до успеха, медиана"
    ws = add(book, "Итоги",["Условие","Успехи","Старты","SR","Медиана расстояния, мм",head],
             [28,13,12,12,24,24],stats,accent)
    for c in ws["D"][1:]:
        c.number_format="0%"
    comparisons = [[a,b,*matches(table,a,b)] for a,b in pairs]
    add(book, "Парное сравнение", ["А","Б","Обе","Только А","Только Б","Ни одна"],
        [25,25,14,14,14,14],comparisons,accent)
    add(book,"Карта успехов",["Seed",*keys],[16,*[max(13,len(k)+3) for k in keys]],matrix,accent,True)
    add(book,"Замеры",["Условие","№","Seed","Успех","Шаги","До цели, мм","Исход"],
        [27,8,17,11,11,15,27],detail,accent)
    print(sprint, stats, comparisons)
    book.save(path / "measurements.xlsx")


if __name__=="__main__":
    build("sprint3","results",
          ["baseline","baseline_noise","max_iters_500","max_iters_500_noise",
           "box_target_strong","qpos_strong","box_target_zero"],
          [("baseline","baseline_noise"),("max_iters_500","max_iters_500_noise"),
           ("baseline","max_iters_500")],10,"006655")
    build("sprint4","measurements",["small","best","last","expert"],
          [("best","last"),("small","best"),("best","expert")],20,"244977")
