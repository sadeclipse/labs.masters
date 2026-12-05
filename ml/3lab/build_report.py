import json
from pathlib import Path

import nbformat
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
TEMPLATE = ROOT / "1lab" / "ml1_Nedoviziy.docx"
NOTEBOOK = BASE / "lab3.ipynb"
RESULTS_PATH = BASE / "artifacts" / "results.json"
FIG_DIR = BASE / "artifacts" / "figures"
OUTPUT = BASE / "ml3_Nedoviziy.docx"

R = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
D = R["dataset"]
SPLIT = R["split"]
MODELS = {row["name"]: row for row in R["models"]}
ORDER = R["model_order"]
BEST = R["best_model"]
BEST_ROW = MODELS[BEST]
ALPHA = R["alpha_curves"]
FI = R["feature_importance"]
COEF = R["coefficients"]
CAT_ERR = R["category_error"]
CORR = R["correlations"]
GROUP = R["group_means"]


def number(value, digits=3):
    return f"{value:.{digits}f}".replace(".", ",")


def money(value, digits=2):
    return f"{value:.{digits}f}".replace(".", ",")


def percent(value, digits=1):
    return f"{value * 100:.{digits}f}".replace(".", ",") + " %"


def count(value):
    return f"{value:,}".replace(",", " ")


def param_text(params):
    if not params:
        return "—"
    parts = []
    for key, value in params.items():
        if isinstance(value, float):
            parts.append(f"{key} = {value:.4g}".replace(".", ","))
        else:
            parts.append(f"{key} = {value}")
    return "; ".join(parts)


lin = MODELS["LinearRegression"]
ridge = MODELS["Ridge"]
lasso = MODELS["Lasso"]
rf = MODELS["RandomForest"]
xgb = MODELS["XGBoost"]
best = MODELS[BEST]
rmse_gain = (lin["test_rmse"] - best["test_rmse"]) / lin["test_rmse"] * 100
brand_values = list(GROUP["brand_tier"].values())
family_values = list(GROUP["fragrance_family"].values())
gender_values = list(GROUP["gender_target"].values())
category_values = GROUP["perfume_category"]
rf_importance = {item["feature"]: item["importance"] for item in FI["RandomForest"]}
xgb_importance = {item["feature"]: item["importance"] for item in FI["XGBoost"]}
category_errors = {row["perfume_category"]: row for row in CAT_ERR}

doc = Document(TEMPLATE)
body = doc.element.body
for child in list(body):
    if child.tag != qn("w:sectPr"):
        body.remove(child)

section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.left_margin = Cm(3)
section.right_margin = Cm(1.5)
section.top_margin = Cm(2)
section.bottom_margin = Cm(2)
section.header_distance = Cm(1.25)
section.footer_distance = Cm(1.25)
section.different_first_page_header_footer = True

styles = doc.styles

normal = styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(14)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.first_line_indent = Cm(1.25)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


for style_name, size in [("Heading 1", 14), ("Heading 2", 14), ("Heading 3", 14)]:
    style = styles[style_name]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.paragraph_format.first_line_indent = Cm(0)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.space_before = Pt(12)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.keep_with_next = True
    style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

caption_style = styles.add_style("FigureCaption", 1)
caption_style.font.name = "Times New Roman"
caption_style.font.size = Pt(12)
caption_style.paragraph_format.first_line_indent = Cm(0)
caption_style.paragraph_format.line_spacing = 1.0
caption_style.paragraph_format.space_before = Pt(6)
caption_style.paragraph_format.space_after = Pt(6)
caption_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

table_caption_style = styles.add_style("TableCaption", 1)
table_caption_style.font.name = "Times New Roman"
table_caption_style.font.size = Pt(12)
table_caption_style.paragraph_format.first_line_indent = Cm(0)
table_caption_style.paragraph_format.line_spacing = 1.0
table_caption_style.paragraph_format.space_before = Pt(6)
table_caption_style.paragraph_format.space_after = Pt(2)
table_caption_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
table_caption_style.paragraph_format.keep_with_next = True

code_style = styles.add_style("CodeBlock", 1)
code_style.font.name = "Courier New"
code_style.font.size = Pt(8.5)
code_style.paragraph_format.first_line_indent = Cm(0)
code_style.paragraph_format.line_spacing = 1.0
code_style.paragraph_format.space_after = Pt(0)
code_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

list_style = styles.add_style("ListItem", 1)
list_style.font.name = "Times New Roman"
list_style.font.size = Pt(14)
list_style.paragraph_format.line_spacing = 1.5
list_style.paragraph_format.space_after = Pt(0)
list_style.paragraph_format.left_indent = Cm(1.25)
list_style.paragraph_format.first_line_indent = Cm(-0.6)
list_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def set_run_font(run, name="Times New Roman", size=14, bold=None, italic=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)


def centered(text, size=14, bold=False, space_after=0):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(space_after)
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return paragraph


def add_heading(text, level):
    paragraph = doc.add_heading(text, level=level)
    paragraph.paragraph_format.first_line_indent = Cm(0)
    return paragraph


def add_body(text):
    paragraph = doc.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.25)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(0)
    return paragraph


def add_list_item(text):
    paragraph = doc.add_paragraph(text, style="ListItem")
    return paragraph


def add_theory_subheading(text):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    paragraph.paragraph_format.first_line_indent = Cm(1.25)
    paragraph.paragraph_format.line_spacing = 1.5
    run = paragraph.add_run(text)
    set_run_font(run, size=14, italic=True)
    return paragraph


def add_figure(filename, caption, width_cm=16):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    run.add_picture(str(FIG_DIR / filename), width=Cm(width_cm))
    caption_paragraph = doc.add_paragraph(f"Рисунок {caption}", style="FigureCaption")
    return caption_paragraph


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")
        borders.append(element)
    tbl_pr.append(borders)


def add_table(caption, headers, rows, font_size=9, column_widths=None):
    doc.add_paragraph(f"Таблица {caption}", style="TableCaption")
    table = doc.add_table(rows=1, cols=len(headers))
    set_table_borders(table)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_cells = table.rows[0].cells
    for index, header in enumerate(headers):
        cell = header_cells[index]
        cell.text = ""
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(str(header))
        set_run_font(run, size=font_size, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cell = cells[index]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.alignment = (
                WD_ALIGN_PARAGRAPH.LEFT if index == 0 else WD_ALIGN_PARAGRAPH.CENTER
            )
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(str(value))
            set_run_font(run, size=font_size)
    if column_widths:
        for row in table.rows:
            for index, width in enumerate(column_widths):
                row.cells[index].width = Cm(width)
    all_rows = list(table.rows)
    for row in all_rows:
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
    header_tr_pr = all_rows[0]._tr.get_or_add_trPr()
    header_tr_pr.append(OxmlElement("w:tblHeader"))
    for row in all_rows[:-1]:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = True
    doc.add_paragraph()
    return table


def add_toc():
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run()
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "begin")
    fld_char.set(qn("w:dirty"), "true")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "Обновите поле оглавления (F9)."
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    run._r.append(text)
    run._r.append(fld_char3)
    settings = doc.settings.element
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    settings.append(update_fields)


for _ in range(1):
    centered("")
centered("МИНОБРНАУКИ РОССИИ", bold=True)
centered("САНКТ–ПЕТЕРБУРГСКИЙ ГОСУДАРСТВЕННЫЙ", bold=True)
centered("ЭЛЕКТРОТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ", bold=True)
centered("«ЛЭТИ» ИМ. В.И. УЛЬЯНОВА (ЛЕНИНА)", bold=True)
centered("Кафедра вычислительной техники", bold=True)
for _ in range(5):
    centered("")
centered("ОТЧЕТ", size=16, bold=True)
centered("по лабораторной работе №3", bold=True)
centered("по дисциплине «Машинное обучение»", bold=True)
centered("Тема: «Регрессия»", bold=True)
for _ in range(6):
    centered("")

signature_table = doc.add_table(rows=2, cols=3)
signature_table.alignment = WD_TABLE_ALIGNMENT.CENTER
signature_table.autofit = True
signature_rows = [
    ("Студент гр. 2387", "________________", "Недовизий А.И."),
    ("Преподаватель", "________________", "Турсуков Н.О."),
]
for row_index, row_values in enumerate(signature_rows):
    for column_index, value in enumerate(row_values):
        cell = signature_table.cell(row_index, column_index)
        cell.text = ""
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        if column_index == 0:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif column_index == 1:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = paragraph.add_run(value)
        set_run_font(run, size=14)
for row in signature_table.rows:
    row.cells[0].width = Cm(6)
    row.cells[1].width = Cm(5)
    row.cells[2].width = Cm(5)

for _ in range(4):
    centered("")
centered("Санкт–Петербург")
centered("2026")
doc.add_page_break()

paragraph = doc.add_paragraph()
paragraph.paragraph_format.first_line_indent = Cm(0)
run = paragraph.add_run("Оглавление")
set_run_font(run, size=14, bold=True)
add_toc()
doc.add_page_break()

add_heading("Цель работы", 1)
add_body(
    "Закрепить навыки предобработки данных и применения методов машинного обучения "
    "для решения задач регрессии."
)

add_heading("Задачи", 1)
tasks = [
    "1. Провести предварительную обработку данных: визуализировать значимые признаки, выполнить очистку данных, построить матрицу корреляций и подготовить признаки к обучению регрессионных моделей.",
    "2. Обучить модели регрессии и подобрать гиперпараметры: линейную регрессию, Ridge, Lasso, Random Forest Regressor и XGBoost.",
    "3. Оценить качество моделей: вывести MAE, MSE, RMSE, R² и MAPE, провести 3-fold кросс-валидацию, сравнить прогнозы с реальными значениями на отложенной выборке, построить графики и проанализировать важность признаков.",
]
for task in tasks:
    add_list_item(task)

add_heading("Теория", 1)
add_theory_subheading("Постановка задачи регрессии")
add_body(
    "Регрессия — это задача обучения с учителем, в которой по вектору признаков x "
    "требуется предсказать непрерывное числовое значение y. В отличие от классификации, "
    "ответом является не номер класса, а число: цена, температура, время, объём продаж. "
    "Качество модели измеряется расстоянием между предсказанием ŷ и истинным значением y. "
    "Модель обучается на тренировочной выборке, гиперпараметры подбираются по валидации "
    "или кросс-валидации, а итоговое качество проверяется на отложенной тестовой выборке, "
    "которая не участвовала ни в обучении, ни в подборе параметров."
)
add_theory_subheading("Линейная регрессия")
add_body(
    "Линейная регрессия предполагает, что целевая переменная линейно зависит от признаков: "
    "y = w0 + w1x1 + … + wpxp + ε. Коэффициенты подбираются минимизацией суммы квадратов "
    "ошибок (MSE). Если признаки предварительно стандартизированы, модуль коэффициента "
    "показывает, на сколько долларов меняется прогноз при изменении признака на одно "
    "стандартное отклонение. Линейная модель проста, быстро обучается и интерпретируется, "
    "но чувствительна к мультиколлинеарности и неверной форме зависимости. При сильной "
    "корреляции признаков коэффициенты становятся неустойчивыми, хотя прогноз может "
    "оставаться приемлемым."
)
add_theory_subheading("Регуляризация: Ridge и Lasso")
add_body(
    "Регуляризация добавляет к функции потерь штраф за большие коэффициенты и тем самым "
    "борется с переобучением и мультиколлинеарностью. Ridge использует L2-штраф: "
    "MSE + α·Σwj². Он плавно уменьшает все коэффициенты, но почти никогда не делает их "
    "ровно нулевыми. Lasso использует L1-штраф: MSE + α·Σ|wj|. Такой штраф может обнулять "
    "часть коэффициентов, поэтому Lasso одновременно является встроенным отбором признаков. "
    "Параметр α управляет силой регуляризации: при α = 0 получается обычная линейная "
    "регрессия, при слишком большом α модель недообучается. Перед регуляризацией признаки "
    "обязательно масштабируют, иначе штраф будет зависеть от единиц измерения. Подробное "
    "сравнение L1 и L2 приведено в отдельном конспекте."
)
add_theory_subheading("Random Forest Regressor")
add_body(
    "Random Forest — ансамбль решающих деревьев. Каждое дерево обучается на bootstrap-"
    "подвыборке объектов, а при построении каждого разбиения рассматривается случайное "
    "подмножество признаков. Прогнозы деревьев усредняются. За счёт усреднения лес снижает "
    "дисперсию по сравнению с одним деревом и устойчивее к выбросам и шуму. Основные "
    "гиперпараметры: число деревьев n_estimators, максимальная глубина max_depth, "
    "минимальное число объектов в листе min_samples_leaf и число признаков max_features. "
    "Лес не требует масштабирования признаков, но хуже экстраполирует за пределы обучающей "
    "выборки: прогнозы деревьев ограничены диапазоном значений в листьях."
)
add_theory_subheading("Градиентный бустинг и XGBoost")
add_body(
    "Градиентный бустинг строит ансамбль последовательно: каждое следующее дерево "
    "обучается исправлять ошибки уже построенных деревьев, приближая градиент функции "
    "потерь. XGBoost — эффективная реализация бустинга с L1/L2-регуляризацией, "
    "ограничением глубины и случайными подвыборками. Темп обучения learning_rate "
    "определяет вклад каждого дерева: меньший темп требует больше деревьев, но часто даёт "
    "лучшее качество. Глубина max_depth управляет сложностью деревьев, subsample и "
    "colsample_bytree — долями объектов и признаков, используемых при построении. "
    "Бустинг хорошо работает на табличных данных, но требует аккуратного подбора "
    "параметров и контроля переобучения."
)
add_theory_subheading("Метрики качества регрессии")
add_body(
    "MAE (Mean Absolute Error) — средняя абсолютная ошибка, измеряется в тех же единицах, "
    "что и целевая переменная, и легко интерпретируется. MSE (Mean Squared Error) — "
    "средний квадрат ошибки; сильнее штрафует крупные промахи. RMSE — корень из MSE, "
    "возвращает ошибку в исходных единицах. R² показывает долю дисперсии целевой "
    "переменной, объяснённую моделью: R² = 1 − SS_res/SS_tot. R² = 1 соответствует "
    "идеальному прогнозу, R² = 0 — прогнозу средним, отрицательные значения означают, что "
    "модель хуже константы. MAPE — средняя абсолютная процентная ошибка; она безразмерна, "
    "но неустойчива при значениях, близких к нулю, и сильно штрафует дешёвые объекты. "
    "Поэтому выводы делаются по совокупности метрик, а не по одной."
)
add_theory_subheading("Кросс-валидация")
add_body(
    "Кросс-валидация разбивает тренировочные данные на K частей: модель K раз обучается "
    "на K − 1 части и проверяется на оставшейся. В работе используется 3-fold CV: это "
    "компромисс между устойчивостью оценки и временем подбора гиперпараметров. Все шаги "
    "предобработки должны находиться внутри Pipeline, иначе средние, масштабы и "
    "кодировщики, вычисленные по всей выборке, приведут к утечке информации и завышенной "
    "оценке качества. Тестовая выборка остаётся нетронутой до финальной оценки."
)

add_heading("Выполнение работы", 1)
add_heading("1. Предварительная обработка данных", 2)
add_body(
    f"В качестве набора данных выбран датасет Perfume Type Classification, содержащий "
    f"{count(D['n_rows_raw'])} записей и 11 столбцов. Целевая переменная — "
    f"price_usd, непрерывная цена аромата в долларах США. Признаки описывают стойкость, "
    f"интенсивность шлейфа, число верхних нот, концентрацию эфирных масел, семейство "
    f"аромата, ценовой сегмент бренда, целевую аудиторию, наличие спирта и признак "
    f"лимитированного выпуска. Переменная perfume_category, бывшая целевой в лабораторных "
    f"работах №1–2, исключена из признаков: это позволяет использовать тот же набор "
    f"признаков, что и в кластеризации, и не подменять регрессию классификацией."
)
add_body(
    f"В исходных данных обнаружено {count(D['n_duplicates'])} дубликатов; после их "
    f"удаления осталось {count(D['n_rows_after_duplicates'])} записей. Пропуски после "
    f"удаления дубликатов: price_usd — {count(D['missing_after_duplicates']['price_usd'])}, "
    f"brand_tier — {count(D['missing_after_duplicates']['brand_tier'])}, "
    f"contains_alcohol — {count(D['missing_after_duplicates']['contains_alcohol'])}. "
    f"Строки с пропуском в целевой переменной удалены: восстанавливать цену искусственно "
    f"нельзя, иначе модель будет обучаться на придуманных значениях. После удаления "
    f"осталось {count(D['n_rows'])} записей. Пропуски в brand_tier и contains_alcohol "
    f"заполняются внутри pipeline: категориальные — строкой Unknown, числовые — медианой."
)
add_body(
    f"Средняя цена составляет {money(D['target_stats']['mean'])} $, медиана — "
    f"{money(D['target_stats']['50%'])} $, стандартное отклонение — "
    f"{money(D['target_stats']['std'])} $, диапазон — от {money(D['target_stats']['min'])} "
    f"до {money(D['target_stats']['max'])} $. Распределение правостороннее: медиана ниже "
    f"среднего, есть длинный хвост дорогих ароматов. Поэтому MAE и RMSE интерпретируются "
    f"в долларах, а MAPE сильно завышается на объектах с низкой ценой. На рисунке 1 цена "
    f"показана теми же четырьмя способами, что и в лабораторной работе №2; на первых трёх "
    f"панелях цвет соответствует категории аромата."
)
add_figure("fig01_target.png", "1 – Распределение целевой переменной price_usd по категориям ароматов", 16)

add_body(
    f"На рисунке 2 приведена матрица корреляций числовых признаков. Наиболее заметные "
    f"связи с ценой: concentration_percent — {number(CORR['concentration_percent'])}, "
    f"longevity_hours — {number(CORR['longevity_hours'])}, sillage_score — "
    f"{number(CORR['sillage_score'])}, top_note_count — {number(CORR['top_note_count'])}, "
    f"contains_alcohol — {number(CORR['contains_alcohol'])}, limited_edition — "
    f"{number(CORR['limited_edition'])}. Это согласуется с предметной областью: более "
    f"концентрированные ароматы стоят дороже и держатся дольше, а число верхних нот "
    f"связано с концентрацией отрицательно. Сильных мультиколлинеарных связей "
    f"(|r| > 0,8) нет."
)
add_figure("fig02_corr.png", "2 – Матрица корреляций числовых признаков", 15)

add_body(
    "На рисунке 3 показаны зависимости цены от концентрации и стойкости. Цвет точек "
    "соответствует категории аромата, легенда показывает соответствие цветов; чёрная "
    "линия — общий линейный тренд. Положительная тенденция выражена отчётливо, но разброс "
    "вокруг линии регрессии большой: при одной и той же концентрации цена может отличаться "
    "в несколько раз. Это заранее ограничивает достижимое качество модели."
)
add_figure("fig03_relationships.png", "3 – Зависимость цены от концентрации и стойкости", 16)

add_body(
    f"На рисунке 4 цена сопоставлена с категориями и категориальными признаками. Средние "
    f"цены по категориям сильно различаются: Eau de Cologne — "
    f"{money(category_values['Eau de Cologne'])} $, Eau de Toilette — "
    f"{money(category_values['Eau de Toilette'])} $, Eau de Parfum — "
    f"{money(category_values['Eau de Parfum'])} $, Perfume Extract — "
    f"{money(category_values['Perfume Extract'])} $. При этом brand_tier даёт средние от "
    f"{money(min(brand_values))} до {money(max(brand_values))} $, fragrance_family — от "
    f"{money(min(family_values))} до {money(max(family_values))} $, gender_target — от "
    f"{money(min(gender_values))} до {money(max(gender_values))} $. Практически все "
    f"категориальные признаки, кроме исключённой perfume_category, не несут информации о "
    f"цене; это объясняет их малый вклад в модели."
)
add_figure("fig04_price_by_groups.png", "4 – Цена в разрезе категорий и категориальных признаков", 16)

add_body(
    "На рисунке 5 концентрация, стойкость и шлейф показаны в виде плотностей "
    "распределения и диаграмм размаха в разрезе категорий — так же, как в лабораторной "
    "работе №2. Каждая категория образует отдельный пик, поэтому общие распределения "
    "выглядят многомодальными: у Perfume Extract самые высокие концентрация, стойкость и "
    "шлейф, у Eau de Cologne — самые низкие, а Eau de Parfum и Eau de Toilette занимают "
    "промежуточное положение. Это объясняет, почему числовые признаки несут информацию о "
    "цене, хотя perfume_category исключена из модели. Бинарные contains_alcohol и "
    "limited_edition имеют низкую вариативность, поэтому их вклад в линейную модель невелик."
)
add_figure("fig05_distributions.png", "5 – Распределения концентрации, стойкости и шлейфа по категориям", 16)

add_body(
    f"Для обучения использованы {D['n_features']} признаков: числовые масштабированы "
    f"StandardScaler, категориальные закодированы OneHotEncoder; пропуски заполняются "
    f"внутри Pipeline. После кодирования получено {D['n_features_encoded']} столбцов. "
    f"Выборка разделена на train и test в пропорции 80/20: "
    f"{count(SPLIT['n_train'])} и {count(SPLIT['n_test'])} объектов соответственно. "
    f"Кросс-валидация — 3-fold, поэтому на каждом фолде предобработка обучается заново "
    f"только на тренировочной части."
)

add_heading("2. Обучение моделей и подбор параметров", 2)
add_body(
    f"LinearRegression обучена без гиперпараметров и служит базовой точкой отсчёта: "
    f"CV RMSE {money(lin['cv_rmse_mean'])} ± {money(lin['cv_rmse_std'])} $, "
    f"CV R² {number(lin['cv_r2_mean'])}; на тесте MAE {money(lin['test_mae'])} $, "
    f"RMSE {money(lin['test_rmse'])} $, R² {number(lin['test_r2'])}. Для Ridge и Lasso "
    f"коэффициент alpha подбирался по сетке из 20 значений; лучшие значения приведены в "
    f"таблице 1. Ridge выбрал alpha = {number(ridge['best_params']['alpha'], 4)}, Lasso — "
    f"alpha = {number(lasso['best_params']['alpha'], 4)}."
)
add_body(
    f"На рисунке 6 показаны кривые CV RMSE в зависимости от alpha. У Ridge кривая почти "
    f"плоская: при 43 560 объектах и 19 признаках регуляризация слабо влияет на прогноз, "
    f"и даже большое alpha лишь немного смещает коэффициенты к нулю. У Lasso выражен "
    f"минимум в районе alpha ≈ 0,2, после чего ошибка заметно растёт из-за слишком "
    f"сильного сжатия коэффициентов. При выбранном alpha Lasso сохранил "
    f"{R['lasso_nonzero']} ненулевых коэффициентов из {R['lasso_total_features']}: "
    f"остались концентрация, стойкость, шлейф, число верхних нот и несколько "
    f"категориальных фиктивных переменных. Это наглядно показывает разницу между L2- и "
    f"L1-регуляризацией: Ridge уменьшает все коэффициенты, Lasso выполняет отбор признаков."
)
add_figure("fig06_alpha.png", "6 – Зависимость CV RMSE от alpha для Ridge и Lasso", 16)
add_table(
    "1 – Лучшие гиперпараметры моделей",
    ["Модель", "Лучшие параметры", "CV RMSE", "Test RMSE", "Test R²"],
    [
        [
            name,
            param_text(MODELS[name]["best_params"]),
            money(MODELS[name]["cv_rmse_mean"]),
            money(MODELS[name]["test_rmse"]),
            number(MODELS[name]["test_r2"]),
        ]
        for name in ORDER
    ],
    font_size=8,
    column_widths=[2.8, 6.4, 2.2, 2.2, 1.9],
)

add_body(
    f"RandomForestRegressor обучался на 300 деревьях; по сетке подбирались max_depth, "
    f"min_samples_leaf и max_features. Лучшая комбинация — "
    f"{param_text(rf['best_params'])}. На кросс-валидации RMSE составила "
    f"{money(rf['cv_rmse_mean'])} ± {money(rf['cv_rmse_std'])} $, R² — "
    f"{number(rf['cv_r2_mean'])}. На тесте MAE {money(rf['test_mae'])} $, RMSE "
    f"{money(rf['test_rmse'])} $, R² {number(rf['test_r2'])}. Разрыв между train R² "
    f"({number(rf['train_r2'])}) и test R² ({number(rf['test_r2'])}) умеренный: лес "
    f"частично запоминает обучающие данные, но не переобучается катастрофически."
)
add_body(
    f"XGBoost подбирался по числу деревьев, глубине, темпу обучения и долям подвыборок. "
    f"Лучшие параметры — {param_text(xgb['best_params'])}. CV RMSE — "
    f"{money(xgb['cv_rmse_mean'])} ± {money(xgb['cv_rmse_std'])} $, CV R² — "
    f"{number(xgb['cv_r2_mean'])}; на тесте MAE {money(xgb['test_mae'])} $, RMSE "
    f"{money(xgb['test_rmse'])} $, R² {number(xgb['test_r2'])}. Это лучший результат по "
    f"тестовой RMSE: он на {number(rmse_gain, 1)} % ниже, чем у линейной регрессии. "
    f"Небольшая глубина (max_depth = {xgb['best_params']['max_depth']}) и 300 деревьев "
    f"оказались достаточными; увеличение сложности не улучшило качество."
)
add_table(
    "2 – Результаты 3-fold кросс-валидации",
    ["Модель", "CV MAE", "CV RMSE", "CV R²", "Время, с"],
    [
        [
            name,
            f"{money(MODELS[name]['cv_mae_mean'])} ± {money(MODELS[name]['cv_mae_std'])}",
            f"{money(MODELS[name]['cv_rmse_mean'])} ± {money(MODELS[name]['cv_rmse_std'])}",
            f"{number(MODELS[name]['cv_r2_mean'])} ± {number(MODELS[name]['cv_r2_std'])}",
            number(MODELS[name]["fit_time"], 1),
        ]
        for name in ORDER
    ],
    font_size=8,
    column_widths=[3.0, 3.4, 3.4, 3.4, 2.2],
)

add_heading("3. Оценка моделей", 2)
add_body(
    f"Итоговые метрики на отложенной тестовой выборке приведены в таблице 3. Лучшей "
    f"моделью по RMSE и R² стал {BEST}: MAE {money(best['test_mae'])} $, RMSE "
    f"{money(best['test_rmse'])} $, R² {number(best['test_r2'])}. Random Forest практически "
    f"не уступает ему (RMSE {money(rf['test_rmse'])} $, R² {number(rf['test_r2'])}), а "
    f"LinearRegression, Ridge и Lasso образуют плотную группу с R² около "
    f"{number(lin['test_r2'])}. Таким образом, нелинейные модели дают прирост всего "
    f"1–2 % по RMSE: зависимость цены в этом наборе данных выражена, но в значительной "
    f"степени линейна, а оставшийся разброс объясняется шумом и пропущенными факторами."
)
add_table(
    "3 – Метрики на тестовой выборке",
    ["Модель", "MAE, $", "MSE, $²", "RMSE, $", "R²", "MAPE, %"],
    [
        [
            name,
            money(MODELS[name]["test_mae"]),
            money(MODELS[name]["test_mse"]),
            money(MODELS[name]["test_rmse"]),
            number(MODELS[name]["test_r2"]),
            percent(MODELS[name]["test_mape"]),
        ]
        for name in ORDER
    ],
    font_size=8,
    column_widths=[3.0, 2.4, 2.8, 2.4, 2.0, 2.4],
)
add_body(
    f"MAPE получилась очень высокой ({percent(lin['test_mape'])} у линейной модели). Это "
    f"не противоречит R²: в данных есть ароматы по 10 $, и абсолютная ошибка в 30–40 $ "
    f"для них даёт сотни процентов. MAPE здесь приведена для полноты, но основными "
    f"метриками выбраны MAE, RMSE и R², которые измеряются в долларах и не штрафуют "
    f"дешёвые объекты несоразмерно."
)
add_figure("fig07_model_comparison.png", "7 – Сравнение моделей по R² и RMSE на тестовой выборке", 16)

add_body(
    "На рисунке 8 показаны диаграммы «прогноз — реальность» для всех пяти моделей. "
    "Идеальный прогноз лежал бы на красной пунктирной линии. Все модели сжимают прогнозы "
    "к среднему: дорогие ароматы систематически недооцениваются, дешёвые — "
    "переоцениваются. У линейных моделей облако шире и ближе к диагонали в области "
    "средних цен; у Random Forest и XGBoost прогнозы сильнее стянуты в диапазон "
    "примерно 50–220 $, потому что деревья не экстраполируют за пределы значений, "
    "встречавшихся в обучающих листьях."
)
add_figure("fig08_pred_vs_actual.png", "8 – Диаграммы «прогноз — реальность» для пяти моделей", 16)

add_body(
    f"На рисунке 9 показан фрагмент тестовой выборки из 150 объектов, отсортированных по "
    f"реальной цене, и прогноз модели {BEST}. Модель уверенно воспроизводит общий тренд, "
    f"но сглаживает резкие выбросы: на дорогих объектах прогноз заметно ниже реальной "
    f"цены. Это ожидаемое поведение модели, обученной минимизировать квадратичную ошибку "
    f"на выборке с большим числом дешёвых ароматов."
)
add_figure("fig09_prediction_line.png", f"9 – Прогноз {BEST} и реальные значения для 150 объектов тестовой выборки", 16)

add_body(
    f"Остатки лучшей модели имеют среднее {money(R['residuals']['mean'])} $ и стандартное "
    f"отклонение {money(R['residuals']['std'])} $; средняя абсолютная ошибка совпадает с "
    f"MAE и равна {money(R['residuals']['mae'])} $. На рисунке 10 видна характерная "
    f"картина: остатки образуют «треугольник», расширяющийся с ростом прогноза, а "
    f"распределение имеет тяжёлые хвосты. Это подтверждает, что модель хуже описывает "
    f"дорогие ароматы и что в данных осталась неучтённая нелинейность или шум."
)
add_figure("fig10_residuals.png", "10 – Остатки лучшей модели на тестовой выборке", 16)

add_body(
    f"Важность признаков приведена на рисунке 11 и в таблице 4. У Random Forest доминируют "
    f"concentration_percent ({number(rf_importance['concentration_percent'])}), "
    f"longevity_hours ({number(rf_importance['longevity_hours'])}) и sillage_score "
    f"({number(rf_importance['sillage_score'])}); у XGBoost концентрация выражена ещё "
    f"сильнее ({number(xgb_importance['concentration_percent'])}), а остальные признаки "
    f"распределены более равномерно. Категориальные признаки получают заметную важность "
    f"только у XGBoost, но их вклад всё равно на порядок меньше концентрации. Это "
    f"согласуется с корреляционным анализом и средними значениями по группам."
)
add_figure("fig11_importance.png", "11 – Важность признаков для Random Forest и XGBoost", 16)
add_table(
    "4 – Важность признаков (топ-8)",
    ["Random Forest", "Важность", "XGBoost", "Важность"],
    [
        [
            FI["RandomForest"][index]["feature"],
            number(FI["RandomForest"][index]["importance"]),
            FI["XGBoost"][index]["feature"],
            number(FI["XGBoost"][index]["importance"]),
        ]
        for index in range(8)
    ],
    font_size=8,
    column_widths=[5.2, 2.4, 5.2, 2.4],
)

add_body(
    f"Коэффициенты линейной регрессии и Lasso приведены на рисунке 12 и в таблице 5. "
    f"Поскольку признаки стандартизированы, коэффициенты можно сравнивать между собой. "
    f"У LinearRegression концентрация даёт +{money(COEF['LinearRegression'][0]['coef'])} $ "
    f"на одно стандартное отклонение, стойкость — "
    f"+{money(COEF['LinearRegression'][1]['coef'])} $, шлейф — "
    f"+{money(COEF['LinearRegression'][2]['coef'])} $, число верхних нот — "
    f"{money(COEF['LinearRegression'][3]['coef'])} $. Lasso оставляет те же главные "
    f"признаки, но обнуляет слабые категориальные эффекты; это делает модель проще для "
    f"интерпретации. Ridge, наоборот, сохраняет все коэффициенты, лишь уменьшая их модули, "
    f"и лучше подходит при сильной корреляции признаков."
)
add_figure("fig12_coefficients.png", "12 – Коэффициенты LinearRegression и Lasso", 16)
add_table(
    "5 – Коэффициенты линейных моделей (топ-8)",
    ["LinearRegression", "Коэф., $", "Lasso", "Коэф., $"],
    [
        [
            COEF["LinearRegression"][index]["feature"],
            money(COEF["LinearRegression"][index]["coef"]),
            COEF["Lasso"][index]["feature"],
            money(COEF["Lasso"][index]["coef"]),
        ]
        for index in range(8)
    ],
    font_size=8,
    column_widths=[5.4, 2.4, 5.4, 2.4],
)

add_body(
    f"В таблице 6 и на рисунке 13 показана абсолютная ошибка по категориям ароматов. "
    f"Наименьшая средняя ошибка у Eau de Cologne "
    f"({money(category_errors['Eau de Cologne']['mae_mean'])} $), затем идут "
    f"Eau de Toilette ({money(category_errors['Eau de Toilette']['mae_mean'])} $), "
    f"Eau de Parfum ({money(category_errors['Eau de Parfum']['mae_mean'])} $) и "
    f"Perfume Extract ({money(category_errors['Perfume Extract']['mae_mean'])} $). "
    f"Абсолютная ошибка растёт вместе с ценой, что естественно для регрессии: дорогие "
    f"ароматы имеют больший разброс в долларах. При этом относительная ошибка у дорогих "
    f"категорий может быть не хуже, чем у дешёвых."
)
add_table(
    "6 – Ошибка по категориям ароматов",
    ["Категория", "Объектов", "MAE, $", "Медиана |ошибки|, $"],
    [
        [
            row["perfume_category"],
            row["n"],
            money(row["mae_mean"]),
            money(row["mae_median"]),
        ]
        for row in sorted(CAT_ERR, key=lambda item: item["mae_mean"])
    ],
    font_size=9,
    column_widths=[5.2, 2.4, 3.2, 4.2],
)
add_figure("fig13_error_by_category.png", "13 – Абсолютная ошибка по категориям ароматов", 16)

add_heading("Выводы", 1)
add_body(
    f"В ходе лабораторной работы освоены предобработка данных и применение методов "
    f"регрессии. Из исходного набора удалено {count(D['n_duplicates'])} дубликатов и "
    f"{count(D['n_target_missing'])} строк с пропуском целевой переменной; после очистки "
    f"осталось {count(D['n_rows'])} объектов. Пропуски в признаках заполняются внутри "
    f"Pipeline, категориальные признаки кодируются OneHotEncoder, числовые "
    f"масштабируются StandardScaler. Итоговая матрица содержит "
    f"{D['n_features_encoded']} признаков; train/test разделены в пропорции 80/20, "
    f"кросс-валидация — 3-fold."
)
add_body(
    f"Сравнение моделей показало, что линейная регрессия, Ridge и Lasso дают практически "
    f"одинаковое качество: R² около {number(lin['test_r2'])} на тесте, RMSE около "
    f"{money(lin['test_rmse'])} $. Регуляризация в этом наборе почти не улучшает прогноз "
    f"из-за большого числа наблюдений и умеренного числа признаков, но Lasso оказалась "
    f"полезна для интерпретации: она оставила {R['lasso_nonzero']} ненулевых "
    f"коэффициентов из {R['lasso_total_features']}, выделив концентрацию, стойкость, "
    f"шлейф и число верхних нот. Ridge сохраняет все коэффициенты и предпочтителен при "
    f"мультиколлинеарности."
)
add_body(
    f"Random Forest и XGBoost улучшили результат: лучшая модель {BEST} показала MAE "
    f"{money(best['test_mae'])} $, RMSE {money(best['test_rmse'])} $ и R² "
    f"{number(best['test_r2'])}; Random Forest близок к ней (R² {number(rf['test_r2'])}). "
    f"Прирост относительно линейной регрессии по RMSE составил {number(rmse_gain, 1)} %. "
    f"Основной вклад в цену вносят concentration_percent, longevity_hours и "
    f"sillage_score; категориальные признаки brand_tier, fragrance_family и gender_target "
    f"почти не влияют на цену. Модели сжимают прогнозы к среднему и недооценивают дорогие "
    f"ароматы, что подтверждается остатками и графиком прогноза на тестовой выборке."
)
add_body(
    f"Полученное качество (R² ≈ 0,41) является умеренным и объясняется синтетическим "
    f"характером набора данных, шумом и отсутствием части факторов. Для улучшения можно "
    f"добавить perfume_category или взаимодействия признаков, использовать более тонкую "
    f"настройку бустинга, квантильную функцию потерь для контроля хвостов и больше данных. "
    f"В целом поставленная цель достигнута: освоены модели регрессии, подбор "
    f"гиперпараметров, кросс-валидация, метрики качества и интерпретация результатов."
)

doc.add_page_break()
add_heading("Приложение А", 1)
add_heading("Исходный код программы", 2)
notebook = nbformat.read(NOTEBOOK, as_version=4)
for cell in notebook.cells:
    if cell.cell_type != "code":
        continue
    source = cell.source.rstrip()
    if not source:
        continue
    for line in source.splitlines():
        paragraph = doc.add_paragraph(line if line else " ", style="CodeBlock")
        paragraph.paragraph_format.space_after = Pt(0)

doc.save(OUTPUT)
print("saved", OUTPUT)
