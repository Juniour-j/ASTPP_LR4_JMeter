# Порівняльні графіки рівнів навантаження (рис. 17–20 у звіті).
# Читає results\u01.jtl, u10.jtl, u25.jtl, u50.jtl і малює 4 картинки в папку charts.
# Запуск з папки lab4:   py charts.py        (потрібен Python 3 і matplotlib: py -m pip install matplotlib)
import csv, collections, statistics as st
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
OUT = HERE / 'charts'
OUT.mkdir(exist_ok=True)
LEVELS = ['01', '10', '25', '50']
THINK = 3.5  # середня пауза таймера 2–5 с


def pct(a, p):
    """Перцентиль так само, як у JMeter: позиція (n+1)*p."""
    a = sorted(a)
    n = len(a)
    pos = (n + 1) * p / 100
    if pos < 1:
        return a[0]
    if pos >= n:
        return a[-1]
    f = int(pos)
    return a[f - 1] + (a[f] - a[f - 1]) * (pos - f)


def kind(url):
    if '/api/' in url:
        return 'api'
    if '/_next/static' in url:
        return 'static'
    if '/uploads' in url or '/assets' in url:
        return 'img'
    return 'page'


def is_page(row):
    # рядок Transaction Controller: мітка «01 Головна» … «07 Вступ»
    return row['label'][:2].isdigit() and row['label'][2:3] == ' '


D = {}
for lv in LEVELS:
    rows = list(csv.DictReader(open(RES / f'u{lv}.jtl', encoding='utf-8')))
    pages = [r for r in rows if is_page(r)]
    reqs = [r for r in rows if not is_page(r)]
    ts = [int(r['timeStamp']) for r in reqs]
    dur = (max(ts) - min(ts)) / 1000
    el = [int(r['elapsed']) for r in reqs]
    by_page = collections.defaultdict(list)
    for r in pages:
        by_page[r['label']].append(int(r['elapsed']))
    by_kind = collections.defaultdict(list)
    for r in reqs:
        by_kind[f"{kind(r['URL'])}:{r['responseCode']}"].append(int(r['elapsed']))
    page_avg = st.mean(int(r['elapsed']) for r in pages) / 1000
    D[lv] = dict(
        users=int(lv), n=len(reqs), rps=len(reqs) / dur, pps=len(pages) / dur,
        fail=sum(r['success'] != 'true' for r in reqs),
        codes=collections.Counter(r['responseCode'] for r in reqs),
        med=pct(el, 50), p95=pct(el, 95), p99=pct(el, 99),
        pages={k: dict(med=pct(v, 50), p95=pct(v, 95)) for k, v in sorted(by_page.items())},
        kinds={k: pct(v, 95) for k, v in by_kind.items()},
        threads=st.mean(int(r['allThreads']) for r in reqs), R=page_avg)

print('Користувачів  Запитів  Запитів/с  Сторінок/с  Невдалих  Медіана  p95  p99   Літтл N   Потоків')
for lv in LEVELS:
    d = D[lv]
    N = d['pps'] * (d['R'] + THINK)
    print(f"{d['users']:>12} {d['n']:>8} {d['rps']:>10.1f} {d['pps']:>11.2f} {d['fail']:>9} {d['med']:>8.0f} {d['p95']:>4.0f} {d['p99']:>4.0f} {N:>9.1f} {d['threads']:>9.1f}")

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.grid': True, 'grid.color': '#e6e6e6',
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.titleweight': 'bold',
                     'axes.titlelocation': 'left', 'legend.frameon': False, 'savefig.dpi': 200})
C = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2']
xs = range(len(LEVELS))
xl = [str(D[l]['users']) for l in LEVELS]

# 1. Пропускна здатність
fig, ax = plt.subplots(figsize=(7.2, 3.6))
pps = [D[l]['pps'] for l in LEVELS]
per_user = D['10']['pps'] / 10
ax.plot(xs, [per_user * D[l]['users'] for l in LEVELS], '--', color='#9a9a9a', label='пропорційно до рівня 10')
ax.plot(xs, pps, '-o', lw=2, color=C[0], label='виміряно')
for x, v in zip(xs, pps):
    ax.annotate(f'{v:.2f}'.replace('.', ','), (x, v), textcoords='offset points', xytext=(0, 9), ha='center')
ax.set_xticks(list(xs), xl); ax.set_xlabel('Користувачів'); ax.set_ylabel('Сторінок за секунду')
ax.set_title('Пропускна здатність росте майже пропорційно'); ax.legend(loc='upper left')
fig.tight_layout(); fig.savefig(OUT / 'c1_throughput.png'); plt.close(fig)

# 2. Час сторінок (медіана, для важких ще p95)
names = list(D['50']['pages'])
heavy = [p for p in names if p.startswith(('01', '05'))]
light = [p for p in names if p not in heavy]
fig, axs = plt.subplots(1, 2, figsize=(9.4, 3.9))
for ax, group, title in [(axs[0], heavy, 'Важкі сторінки (77 запитів)'), (axs[1], light, 'Легкі сторінки')]:
    for i, p in enumerate(group):
        col = C[i] if group is heavy else C[2 + i]
        ax.plot(xs, [D[l]['pages'][p]['med'] / 1000 for l in LEVELS], '-o', lw=2, color=col, label=p)
        if group is heavy:
            ax.plot(xs, [D[l]['pages'][p]['p95'] / 1000 for l in LEVELS], '--', color=col, label=f'{p}, p95')
    ax.set_xticks(list(xs), xl); ax.set_xlabel('Користувачів'); ax.set_title(title, fontsize=11)
    ax.legend(fontsize=8)
axs[0].set_ylabel('Час сторінки, с')
fig.tight_layout(); fig.savefig(OUT / 'c2_pages.png'); plt.close(fig)

# 3. p95 за типом запиту
kinds = [('page:200', 'Сторінка від Next.js (200)'), ('page:308', 'Переадресація (308)'),
         ('api:304', 'API, кеш (304)'), ('static:304', 'JS/CSS, кеш (304)'), ('img:304', 'Картинки, кеш (304)')]
fig, ax = plt.subplots(figsize=(7.6, 4.4))
for i, (k, lab) in enumerate(kinds):
    v = [D[l]['kinds'].get(k, 0) for l in LEVELS]
    ax.plot(xs, v, '-o', lw=2, color=C[i], label=lab)
    ax.annotate(f'{v[-1]:.0f}', (len(LEVELS) - 1, v[-1]), textcoords='offset points', xytext=(8, -3))
ax.set_xticks(list(xs), xl); ax.set_xlabel('Користувачів'); ax.set_ylabel('p95, мс')
ax.set_title('Сповільнюється генерація сторінок, статика з кешу стабільна')
ax.legend(fontsize=9, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=3)
fig.tight_layout(); fig.savefig(OUT / 'c3_types.png'); plt.close(fig)

# 4. Статус-коди
fig, ax = plt.subplots(figsize=(7.2, 3.1))
for j, l in enumerate(LEVELS):
    total = sum(D[l]['codes'].values()); left = 0
    for code, lab, col in [('200', '200 — повна відповідь', C[0]), ('304', '304 — кеш актуальний', C[2]), ('308', '308 — переадресація', C[1])]:
        w = D[l]['codes'].get(code, 0) / total * 100
        ax.barh(j, w, left=left, color=col, edgecolor='white', height=0.62, label=lab if j == 0 else None)
        if w > 7:
            ax.text(left + w / 2, j, f'{w:.0f} %', ha='center', va='center', color='white', fontweight='bold')
        left += w
ax.set_yticks(range(len(LEVELS)), [f'{D[l]["users"]} корист.' for l in LEVELS]); ax.invert_yaxis()
ax.set_xlim(0, 100); ax.set_xlabel('% запитів'); ax.set_title('Чверть запитів — переадресації 308')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.3), ncol=3, fontsize=9)
fig.tight_layout(); fig.savefig(OUT / 'c4_codes.png'); plt.close(fig)

print('Графіки збережено в', OUT)
