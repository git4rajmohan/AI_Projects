"""Render WrenAI feature demo video slides -> PNG frames -> ffmpeg mp4.

All strings are pure ASCII (no glyph boxes from unsupported characters).
Run:  .venv/Scripts/python.exe render_demo_video.py            # frames removed after
      .venv/Scripts/python.exe render_demo_video.py --keep-frames
Out:  wrenai_demo.mp4 (1920x1080, 12fps animation)
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, "demo_frames")
OUT_MP4 = os.path.join(HERE, "wrenai_demo.mp4")
W, H, FPS = 1920, 1080, 12

INK, ACCENT, BG, CARD, SUB = (20, 24, 34), (46, 111, 247), (245, 247, 251), (255, 255, 255), (98, 106, 122)
GREEN, ORANGE = (29, 155, 96), (230, 129, 24)
BAND = (255, 243, 205)  # amber = narration; white cards = live app output


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    try:
        return ImageFont.truetype(name, size)
    except OSError:
        return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def para(draw, xy, text, fnt, max_w, fill=INK, lh=None):
    x, y = xy
    lh = lh or fnt.size + 10
    for line in wrap(draw, text, fnt, max_w):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += lh
    return y


def ease(t):
    return 1 - (1 - t) ** 3


def base(title, kicker=None, step=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y_end = 84 + (34 if kicker else 12) + 62
    # amber narration band behind header + kicker + title
    d.rounded_rectangle([64, 22, W - 64, y_end + 6], 16, fill=BAND)
    d.text((90, 34), "WrenAI x Ollama Cloud - Feature Demo", font=font(26, True), fill=SUB)
    y = 84
    if kicker:
        d.text((90, y), kicker.upper(), font=font(20, True), fill=ACCENT)
        y += 34
    d.text((90, y), title, font=font(44, True), fill=INK)
    y += 62
    if step:
        d.rounded_rectangle([W - 330, 40, W - 90, 92], 26, fill=BAND, outline=(235, 214, 141))
        d.text((W - 312, 50), "Feature %d" % step, font=font(26, True), fill=INK)
    return img, d, y + 30


def narr(d, y, text, size=26):
    """Narration strip: amber background, returns new y for content below."""
    f = font(size)
    lines = wrap(d, text, f, W - 260)
    h = len(lines) * (size + 12) + 22
    d.rounded_rectangle([88, y - 4, W - 88, y - 4 + h], 14, fill=BAND)
    yy = y + 12
    for line in lines:
        d.text((112, yy), line, font=f, fill=INK)
        yy += size + 12
    return y - 4 + h + 28


def card(d, box, title=None):
    d.rounded_rectangle(box, 18, fill=CARD, outline=(228, 233, 240))
    if title:
        d.text((box[0] + 28, box[1] + 22), title, font=font(28, True), fill=INK)
        d.line([box[0] + 28, box[1] + 64, box[2] - 28, box[1] + 64], fill=(235, 239, 244), width=2)


def rows(d, box, headers, data, start=0):
    x0, y0, x1, _ = box
    f = font(24, True)
    cwid = (x1 - x0 - 56) // len(headers)
    for i, h in enumerate(headers):
        d.text((x0 + 28 + i * cwid, y0 + start + 78), h, font=f, fill=SUB)
    d.line([x0 + 28, y0 + start + 116, x1 - 28, y0 + start + 116], fill=(228, 233, 240), width=2)
    fr = font(24)
    yy = y0 + start + 132
    for row in data:
        for i, cell in enumerate(row):
            d.text((x0 + 28 + i * cwid, yy), str(cell), font=fr, fill=INK)
        yy += 40


def bars(d, box, items, t=1.0):
    x0, y0, x1, y1 = box
    f = font(22)
    maxv = max(v for _, v in items)
    bw_full = (x1 - x0) - 420
    yy = y0 + 100
    for label, v in items:
        d.text((x0 + 28, yy + 4), label, font=f, fill=INK)
        bw = int(bw_full * (v / maxv) * t)
        d.rounded_rectangle([x0 + 390, yy, x0 + 390 + max(bw, 8), yy + 30], 8, fill=ACCENT)
        d.text((x0 + 400 + max(bw, 8), yy + 3), format(v, ",.0f"), font=f, fill=INK)
        yy += 52


def code(d, box, lines, t=1.0, size=23):
    x0, y0, x1, _ = box
    f = font(size)
    yy = y0 + 84
    n = max(1, int(len(lines) * t))
    for line in lines[:n]:
        d.text((x0 + 28, yy), line, font=f, fill=(38, 46, 66) if not line.startswith("--") else SUB)
        yy += size + 8


# ---------------- scenes ----------------
def scene_intro(t):
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    e = ease(t)
    d.rectangle([0, 0, W, 8], fill=ACCENT)
    c = int(255 * e)
    d.text((W // 2 - 560, H // 2 - 190), "WrenAI", font=font(120, True), fill=(c, c, c))
    a = int(90 + 165 * e)
    d.text((W // 2 - 560, H // 2 - 30), "GenBI for AI Agents - powered by Ollama Cloud (gpt-oss:120b)",
           font=font(36), fill=(a, a, a))
    a2 = int(120 * e)
    facts = [
        "Text-to-SQL over governed semantic layer",
        "Charts, instructions, SQL memory, auto questions",
        "Docker stack + local DuckDB + Ollama Cloud LLM",
    ]
    for i, fact in enumerate(facts):
        d.text((W // 2 - 560, H // 2 + 70 + i * 52), "-  " + fact, font=font(30), fill=(a2, a2, a2))
    d.text((W - 420, H - 90), "localhost:3000", font=font(30), fill=(a2, a2, a2))
    return img


def scene_stack(t):
    img, d, y = base("The running stack", kicker="Architecture")
    y = narr(d, y, "Five live services - every LLM answer below was produced by gpt-oss:120b on Ollama Cloud.")
    boxes = [
        ("Browser - localhost:3000", "wren-ui (Next.js + GraphQL)", ACCENT),
        ("wren-ai-service", "LiteLLM -> https://ollama.com/v1", ORANGE),
        ("gpt-oss:120b", "Ollama Cloud - chat LLM", GREEN),
        ("wren-engine + DuckDB", "governed SQL execution", (149, 88, 226)),
        ("Qdrant", "vector memory for retrieval", (13, 148, 160)),
    ]
    yy = y + 8
    bw = 1100
    for i, (t1, t2, col) in enumerate(boxes):
        cur = min(1, max(0, t * 3 - i * 0.3))
        if cur <= 0:
            yy += 118
            continue
        x0 = 90 + int(340 * ease(cur))
        d.rounded_rectangle([x0, yy, x0 + bw, yy + 100], 16, fill=CARD, outline=(228, 233, 240))
        d.rectangle([x0, yy, x0 + 10, yy + 100], fill=col)
        d.text((x0 + 34, yy + 16), t1, font=font(30, True), fill=INK)
        d.text((x0 + 34, yy + 56), t2, font=font(24), fill=SUB)
        yy += 118
    x0r = 90 + bw + 60
    card(d, [x0r, y + 8, W - 90, y + 470], "How to read this video")
    d.rounded_rectangle([x0r + 28, y + 100, x0r + 68, y + 136], 8, fill=BAND)
    d.text((x0r + 84, y + 104), "amber strip = narration / what we asked", font=font(24), fill=INK)
    d.rounded_rectangle([x0r + 28, y + 152, x0r + 68, y + 188], 8, fill=CARD, outline=(228, 233, 240))
    d.text((x0r + 84, y + 156), "white card = live application output", font=font(24), fill=INK)
    para(d, (x0r + 28, y + 230), "All white-card data is real: pulled from the running stack while recording.", font(24), W - 90 - x0r - 56)
    return img


DATA_T1 = [
    ["1", "sao paulo", "15,540"],
    ["2", "rio de janeiro", "6,882"],
    ["3", "belo horizonte", "2,773"],
]


def scene_ask(t):
    img, d, y = base("Ask a question -> governed SQL", kicker="Text-to-SQL", step=1)
    y = narr(d, y, 'User asked:  "Which are the top 3 cities with the highest number of orders?"')
    card(d, [90, y + 70, 1040, y + 500], "Generated SQL (step-by-step CTEs)")
    code(d, [90, y + 70, 1040, y + 500], [
        "WITH orders_customers AS (",
        "  SELECT o.order_id, c.customer_city",
        "  FROM olist_orders_dataset o",
        "  JOIN olist_customers_dataset c",
        "    ON o.customer_id = c.customer_id),",
        "city_counts AS (",
        "  SELECT customer_city,",
        "         COUNT(order_id) AS order_count",
        "  FROM orders_customers",
        "  GROUP BY customer_city),",
        "ranked AS (",
        "  SELECT *, DENSE_RANK() OVER (",
        "    ORDER BY order_count DESC) AS rank",
        "  FROM city_counts)",
        "SELECT city, order_count, rank",
        "FROM ranked WHERE rank <= 3",
    ], t, size=21)
    card(d, [1070, y + 70, W - 90, y + 340], "Result - executed on engine")
    rows(d, [1070, y + 70, W - 90, y + 340], ["rank", "city", "orders"], DATA_T1)
    card(d, [1070, y + 370, W - 90, y + 500], "Why it is governed")
    para(d, (1098, y + 452), "MDL models, dry-plan validation and retries keep the SQL correct before it runs.", font(22), W - 90 - 1098 - 28)
    return img


Q6 = "Total shipping cost (freight value) by product category, top 5"
DATA_P6 = [
    ["cama_mesa_banho", "204,693"],
    ["beleza_saude", "182,567"],
    ["moveis_decoracao", "172,749"],
    ["esporte_lazer", "168,608"],
    ["informatica_acessorios", "147,318"],
]


def scene_exec(t):
    img, d, y = base("Ask #2 -> real rows from DuckDB", kicker="Text-to-SQL", step=2)
    y = narr(d, y, 'User asked:  "%s"' % Q6)
    card(d, [90, y + 70, W - 90, y + 330], "Live previewData - engine executed the generated SQL")
    rows(d, [90, y + 70, W - 90, y + 330], ["category (top 5)", "total freight (BRL)"], DATA_P6)
    card(d, [90, y + 360, W - 90, y + 620], "Pipeline stages the question traveled")
    st = ["UNDERSTANDING", "SEARCHING", "PLANNING", "GENERATING", "FINISHED"]
    x = 118
    n = max(1, int(len(st) * t * 1.4))
    for i, s in enumerate(st[:n]):
        col = GREEN if s == "FINISHED" else ACCENT
        d.rounded_rectangle([x, y + 452, x + 300, y + 506], 24, fill=(232, 240, 255))
        d.text((x + 26, y + 464), s, font=font(24, True), fill=col)
        x += 330
    return img


def scene_chart(t):
    img, d, y = base("One-click chart on the answer", kicker="Visualization", step=3)
    y = narr(d, y, "UI action: answer panel -> chart icon -> chart generated for the SQL result.")
    card(d, [90, y + 70, 1060, y + 560], "Chart pipeline (chart_generation)")
    code(d, [90, y + 70, 1060, y + 560], [
        "-- LLM picks chart type + axis mapping",
        'chartType:  "BAR"',
        "status:     FINISHED",
        "",
        "Adjust chart:",
        '  "use bar, by month"  ->  chart_adjustment',
        "  regenerates schema only, no new SQL",
    ], t)
    card(d, [1090, y + 70, W - 90, y + 560], "total freight by category")
    bars(d, [1090, y + 70, W - 90, y + 560], [
        ("cama_mesa_banho", 204693), ("beleza_saude", 182567), ("moveis_decoracao", 172749),
        ("esporte_lazer", 168608), ("informatica_acessorios", 147318),
    ], t=min(1, t * 1.5))
    return img


def scene_rules(t):
    img, d, y = base("Business rules the model obeys", kicker="Instructions & memory", step=4)
    card(d, [90, y + 10, 980, y + 300], "instructionService - createInstruction")
    para(d, (118, y + 104), '"A customer is active if they placed at least one order in the last 30 days."', font(26), 830)
    para(d, (118, y + 200), "Stored (id=1). instructions_retrieval injects it into every relevant prompt.", font(24), 830)
    card(d, [1010, y + 10, W - 90, y + 300], "sqlPairService - createSqlPair")
    para(d, (1038, y + 104), "Question + approved SQL saved as few-shot memory (id=1). Future similar questions recall it via sql_pairs_retrieval.", font(24), 700)
    card(d, [90, y + 330, W - 90, y + 620], "Result on the next question")
    code(d, [90, y + 330, W - 90, y + 620], [
        '-- "How many active customers are there?" now compiles to:',
        "SELECT COUNT(DISTINCT customer_id)",
        "FROM   olist_orders_dataset",
        "WHERE  order_purchase_timestamp >= NOW() - INTERVAL 30 DAY;",
    ], t)
    return img


def scene_reco(t):
    img, d, y = base("AI suggests what to ask next", kicker="Recommendations", step=5)
    y = narr(d, y, "generateProjectRecommendationQuestions -> LLM proposes business questions from the deployed MDL.")
    qs = [
        "How do review scores compare between the Electronics and Furniture categories?",
        "Do Southeast sellers have lower average shipping delays than Northern sellers?",
        "Which product categories incur the highest average freight cost per item?",
        "Which customer segments, by city and state, place the most orders?",
        "How many orders were delivered on time vs late per seller in the top 5 states?",
        "Which payment types dominate high-value orders?",
    ]
    n = max(1, int(len(qs) * min(1, t * 1.6)))
    yy = y + 60
    for i, q in enumerate(qs[:n]):
        d.rounded_rectangle([90, yy, W - 90, yy + 74], 14, fill=CARD, outline=(228, 233, 240))
        d.ellipse([118, yy + 26, 150, yy + 58], fill=(232, 240, 255))
        d.text((128, yy + 30), str(i + 1), font=font(20, True), fill=ACCENT)
        para(d, (170, yy + 22), q, font(24), W - 300, lh=28)
        yy += 90
    return img


def scene_mdl(t):
    img, d, y = base("9 governed models deployed", kicker="Semantic layer (MDL)", step=6)
    models = [
        "olist_customers_dataset", "olist_geolocation_dataset", "olist_order_items_dataset",
        "olist_order_payments_dataset", "olist_order_reviews_dataset", "olist_orders_dataset",
        "olist_products_dataset", "olist_sellers_dataset", "product_category_name_translation",
    ]
    x0, y0 = 90, y + 10
    cw, ch, g = 560, 66, 14
    n = max(1, int(len(models) * min(1, t * 1.8)))
    for i, m in enumerate(models[:n]):
        r, c = divmod(i, 3)
        bx = [x0 + c * (cw + g), y0 + r * (ch + g), x0 + c * (cw + g) + cw, y0 + r * (ch + g) + ch]
        d.rounded_rectangle(bx, 12, fill=CARD, outline=(228, 233, 240))
        d.rectangle([bx[0], bx[1], bx[0] + 8, bx[3]], fill=ACCENT)
        d.text((bx[0] + 26, bx[1] + 18), m, font=font(24, True), fill=INK)
    d.text((90, y0 + 3 * (ch + g) + 14), "Every question is planned against these models - not raw SQL guesswork.", font=font(26), fill=SUB)
    return img


def scene_dash(t):
    img, d, y = base("Dashboards - answers become live panels", kicker="Dashboards", step=7)
    y = narr(d, y, 'UI action: answer panel -> "Add to dashboard" -> chart joins dashboard id=1.')
    card(d, [90, y + 70, 900, y + 500], "Dashboard item (BAR, from answer #1)")
    bars(d, [90, y + 70, 900, y + 500], [
        ("sao paulo", 15540), ("rio de janeiro", 6882), ("belo horizonte", 2773),
    ], t=min(1, t * 1.4))
    card(d, [930, y + 70, W - 90, y + 500], "Layout engine")
    code(d, [930, y + 70, W - 90, y + 500], [
        "updateDashboardItemLayouts:",
        "  [{ itemId: 1,",
        "     x: 0, y: 0,",
        "     w: 4, h: 4 }]",
        "",
        "Auto-refresh jobs keep items",
        "in sync with the engine.",
    ], t)
    return img


def scene_rel(t):
    img, d, y = base("Relationships - joins the engine knows", kicker="Semantic layer", step=8)
    y = narr(d, y, "Modeling -> createRelation:  orders.customer_id  --MANY_TO_ONE-->  customers.customer_id")
    card(d, [90, y + 70, W - 90, y + 360], "What Wren generated")
    code(d, [90, y + 70, W - 90, y + 360], [
        "createRelation(data: {",
        "  fromModelId: 12, fromColumnId: 64,   # orders.customer_id",
        "  toModelId: 10,  toColumnId: 53,      # customers.customer_id",
        "  type: MANY_TO_ONE })",
        "-> relation id=10, MDL condition:",
        '  "olist orders".customer_id = "olist customers".customer_id',
    ], t)
    card(d, [90, y + 390, W - 90, y + 620], "Why it matters")
    para(d, (118, y + 452), "The engine rewrites JOINs automatically. Questions like reviews-by-state just worked - no manual join SQL.", font(24), W - 90 - 118 - 28)
    return img


def scene_cf(t):
    img, d, y = base("Calculated fields - new columns from expressions", kicker="Semantic layer", step=9)
    card(d, [90, y + 10, W - 90, y + 300], "Created on the fly, validated by the engine")
    code(d, [90, y + 10, W - 90, y + 300], [
        "createCalculatedField(data: {",
        '  modelId: 15, name: "review_score_squared",',
        "  expression: EXP, lineage: [85] })",
        "-> column id=105, type DOUBLE -> deploy(force) -> SUCCESS",
    ], t)
    card(d, [90, y + 330, W - 90, y + 620], "Supported expressions")
    para(d, (118, y + 412), "Aggregations: sum - avg - count - min - max.  Math: abs - ceil - floor - round - exp - ln - log10 - cbrt - sign.  Strings: length - reverse - count_if.", font(24), W - 90 - 118 - 28)
    return img


def scene_corr(t):
    img, d, y = base("Ask survives bad phrasing - SQL correction", kicker="Reliability", step=10)
    y = narr(d, y, 'Question even contains "show invalid columns" (not a real field in the schema).')
    card(d, [90, y + 70, W - 90, y + 420], "What the LLM returned after correction")
    code(d, [90, y + 70, W - 90, y + 420], [
        "SELECT  c.customer_state AS state,",
        "        AVG(r.review_score) AS average_review_score,",
        "        '' AS invalid_columns        -- harmless placeholder",
        "FROM olist_orders_dataset o",
        "JOIN olist_customers_dataset c ON o.customer_id = c.customer_id",
        "JOIN olist_order_reviews_dataset r ON r.order_id = o.order_id",
        "GROUP BY c.customer_state ORDER BY c.customer_state",
    ], t)
    card(d, [90, y + 450, W - 90, y + 620], "Then it actually ran")
    rows(d, [90, y + 450, W - 90, y + 620], ["state", "avg score"], [["AC", "4.05"], ["AL", "3.75"], ["AM", "4.18"], ["AP", "4.19"]])
    return img


def scene_adj(t):
    img, d, y = base("Adjust an existing chart - no new SQL", kicker="Visualization", step=11)
    y = narr(d, y, "adjustThreadResponseChart(responseId: 1, chartType: PIE) - reuses the answer, replaces only the chart schema.")
    card(d, [90, y + 10, 900, y + 400], "Adjustment pipeline (chart_adjustment)")
    code(d, [90, y + 10, 900, y + 400], [
        "Before:  chartType BAR",
        "After:   chartType PIE  [OK]",
        "",
        "chartDetail.adjustment: true",
        "status: FINISHED",
        "SQL untouched - same governed query",
    ], t)
    card(d, [930, y + 10, W - 90, y + 400], "Why this matters")
    para(d, (958, y + 88), 'Refine visuals via conversation: "use bar, by month" regenerates only the chart spec - cheap, fast, data stays governed.', font(24), W - 90 - 958 - 28)
    card(d, [90, y + 430, W - 90, y + 640], "Thread-level follow-ups (thread 1)")
    para(d, (118, y + 512), 'Two follow-up questions auto-generated FINISHED: (1) city-level customer segments by quartiles of avg order value vs total sales share; (2) delivery delay + review score, top-3-city sellers vs others.', font(24), W - 90 - 118 - 28)
    return img


def scene_summary(t):
    img, d, y = base("All features verified", kicker="Summary")
    results = [
        ("Text-to-SQL threads (3 questions, end-to-end)", GREEN),
        ("Governed execution -> real rows (previewData)", GREEN),
        ("Chart generation (BAR) + adjustment (BAR->PIE)", GREEN),
        ("Instructions + SQL pairs memory saved", GREEN),
        ("Project + thread recommended questions (LLM)", GREEN),
        ("Dashboard item created + layout saved", GREEN),
        ("Relationship (MANY_TO_ONE) across models", GREEN),
        ("Calculated field + force redeploy SUCCESS", GREEN),
        ("SQL correction survived invalid phrasing", GREEN),
        ("9 MDL models deployed & queryable", GREEN),
        ("Answer streaming UI-side (SSE)", ORANGE),
    ]
    yy = y + 10
    for i, (txt, col) in enumerate(results):
        a = min(1, t * 6 - i * 0.4)
        if a <= 0:
            yy += 56
            continue
        d.ellipse([100, yy + 8, 132, yy + 40], fill=col)
        d.text((112, yy + 12), "V" if col == GREEN else "!", font=font(24, True), fill=(255, 255, 255))
        d.text((160, yy + 10), txt, font=font(26), fill=INK)
        yy += 56
    d.text((90, yy + 30), "amber = narration | white cards = live app output | try it: http://localhost:3000", font=font(28, True), fill=ACCENT)
    return img


SCENES = [
    (scene_intro, 3.2, ""),
    (scene_stack, 5.0, ""),
    (scene_ask, 7.0, "feature1"),
    (scene_exec, 6.0, "feature2"),
    (scene_chart, 6.0, "feature3"),
    (scene_rules, 6.0, "feature4"),
    (scene_reco, 6.0, "feature5"),
    (scene_mdl, 5.0, "feature6"),
    (scene_dash, 6.0, "feature7"),
    (scene_rel, 6.5, "feature8"),
    (scene_cf, 6.0, "feature9"),
    (scene_corr, 7.0, "feature10"),
    (scene_adj, 7.0, "feature11"),
    (scene_summary, 6.0, "summary"),
]


def main():
    os.makedirs(FRAMES, exist_ok=True)
    idx = 0
    for scene, secs, _ in SCENES:
        n = int(secs * FPS)
        for i in range(n):
            t = i / max(1, n - 1)
            img = scene(t)
            img.save(os.path.join(FRAMES, "f%04d.png" % idx))
            idx += 1
    print("rendered %d frames to %s" % (idx, FRAMES))

    import subprocess
    cmd = ["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f%04d.png"),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20", OUT_MP4]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("ffmpeg exit:", r.returncode)
    if r.returncode != 0:
        print(r.stderr[-1500:])
    else:
        print("wrote", OUT_MP4, "(%d KB)" % (os.path.getsize(OUT_MP4) // 1024))

    if "--keep-frames" not in __import__("sys").argv:
        import shutil
        shutil.rmtree(FRAMES, ignore_errors=True)


if __name__ == "__main__":
    main()
