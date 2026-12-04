import plotly.graph_objects as go
import streamlit as st

from data import (COLAB_LIMIT_S, COVER_MIN, IOU_MIN, OVER_MAX, bounds, eval_index, official_reports, read_report,
                  report_chunk, report_kind, report_note, report_stamp, run_table)
from theme import badge, chart, header, hero, pal, style

header("공개 형상 공식 결과",
       "교수님이 공개한 형상 6개를 최종 테스트와 같은 코랩 무료 CPU에서 풀고 채점기로 채점한 값입니다(형상마다 5분 "
       "안이어야 함). 계산 시간은 채점을 뺀 풀이 시간입니다.")
reps = official_reports()
if not reps:
    st.info("results/ 에 코랩 기록(report_public_*_colab.csv)이 없습니다.")
    st.stop()
P = pal()
left, right = st.columns([3, 1], vertical_alignment="bottom")
# 처음에는 실제로 쓰는 조각 길이(원래 길이 = 코드 기본값)의 가장 최근 기록을 보인다(다른 길이는 시험 기록)
base = next((i for i, q in enumerate(reps) if report_chunk(q) in ("원래 길이", "")), 0)
p = right.selectbox("측정 기록", reps, index=base,
                    format_func=lambda q: f"{report_stamp(q)} ({report_kind(q)}" + (f" · {report_chunk(q)})" if report_chunk(q) else ")"))
# 보고서 양식(분, 소수 둘째 자리)과 바로 견줄 수 있게 시간을 분으로도 본다(2026-12-03 사용자 요청)
minutes = right.toggle("분으로 보기", key="home_minutes")
K, U, NF = (60, "분", "%.2f") if minutes else (1, "s", "%.1f")


def tv(x: float) -> str:
    """초 값을 고른 단위의 글로(분은 소수 둘째 자리, 초는 첫째 자리)."""
    return f"{x / K:,.2f} {U}" if minutes else f"{x:,.1f} {U}"


kind = report_kind(p)
same = [q for q in reps if report_kind(q) == kind]       # 같은 환경 기록끼리만 견준다(코랩 ↔ 노트북은 빠르기가 달라서)
i = same.index(p)
df = read_report(p)
b = bounds("tests")
df["이론상 최소(s)"] = df["모델"].map(lambda m: b.get(m, {}).get("bound_s"))
df["최소의 몇 배"] = df["makespan(s)"] / df["이론상 최소(s)"]
prev = read_report(same[i + 1]) if i + 1 < len(same) else None
ms, ct = df["makespan(s)"].sum(), df["계산 시간(s)"].sum()
with left:
    if prev is not None:
        dm = ms / prev["makespan(s)"].sum() - 1
        hero("공개 6개 makespan 합계", tv(ms),
             f"{'▼' if dm < 0 else '▲'} {abs(dm) * 100:.2f}%  앞 {kind} 기록({report_stamp(same[i + 1])}) 대비",
             good=dm < 0 if abs(dm) > 1e-9 else None)
    else:
        hero("공개 6개 makespan 합계", tv(ms))
note = report_note(p)
if note:
    st.caption(note)

c = st.columns(4)
dt = None if prev is None else f"{(ct / prev['계산 시간(s)'].sum() - 1) * 100:+.1f}%"
c[0].metric(f"계산 시간 합계 ({kind})", tv(ct), dt, delta_color="inverse", border=True)
c[1].metric("통과", f"{(df['통과'] == 'PASS').sum()} / {len(df)}", border=True)
c[2].metric("충돌", f"{int(df['충돌'].sum())}", border=True)
c[3].metric("이론상 최소의 몇 배", f"{ms / df['이론상 최소(s)'].sum():.2f}", border=True,
            help="겹침·이동·대기 없이, 넓은 층은 세 대가, 좁은 층(가장 먼 두 점이 200 mm 이하)은 한 대가 쌓는다고 친 시간 대비. "
                 "실제로는 팔 거리 때문에 세 대가 다 못 붙는 일이 많아 낙관적인 값이다.")

mcol, ccol = f"makespan({U})", f"계산 시간({U})"
cols = ["모델", mcol, ccol, "통과", "충돌", "겹침 점수", "최소의 몇 배"]
if kind == "코랩":
    over = df[df["계산 시간(s)"] > COLAB_LIMIT_S]
    st.caption(f"⏱ 코랩 5분({COLAB_LIMIT_S:.0f} s) 기준: " + (f"{len(df)}개 모두 안에 들어왔습니다." if over.empty else
               "넘은 형상 " + ", ".join(f"{m} ({tv(t) if minutes else f'{t:.0f} s'})"
                                       for m, t in zip(over["모델"], over["계산 시간(s)"]))))
    df["5분 안"] = df["계산 시간(s)"].map(lambda t: "✅" if t <= COLAB_LIMIT_S else "⛔")
    cols.insert(3, "5분 안")

st.subheader("모델별 결과")
l, r = st.columns([3, 2])
view = df.assign(통과=df["통과"].map(badge), **{mcol: df["makespan(s)"] / K, ccol: df["계산 시간(s)"] / K})[cols]
l.dataframe(view, hide_index=True, width="stretch",
            column_config={mcol: st.column_config.NumberColumn(format=NF),
                           ccol: st.column_config.NumberColumn(format=NF),
                           "겹침 점수": st.column_config.NumberColumn(format="%.4f"),
                           "최소의 몇 배": st.column_config.ProgressColumn(format="%.2f", min_value=0, max_value=4)})
fig = go.Figure(go.Bar(y=df["모델"], x=df["최소의 몇 배"], orientation="h", marker_color=P["series"][0],
                       text=df["최소의 몇 배"].map(lambda v: f"{v:.2f}"), textposition="outside", textfont=dict(color=P["ink2"]),
                       hovertemplate="모델 %{y}<br>이론상 최소의 %{x:.2f}배<extra></extra>"))
fig.add_vline(x=1, line_color=P["axis"], line_width=1)
style(fig, height=300, legend=False, title="이론상 최소 시간의 몇 배인가")
fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
fig.update_xaxes(range=[0, float(df["최소의 몇 배"].max()) * 1.18])
with r:
    chart(fig)
    st.caption("세로선이 이론상 최소(1배)입니다. 1에 가까울수록 더 줄일 여지가 적습니다.")

st.subheader(f"공식 측정 기록 ({kind})")
hist = []
for q in reversed(same):
    d = read_report(q)
    hist.append({"기록": report_stamp(q), "makespan 합계(s)": d["makespan(s)"].sum(), "계산 시간 합계(s)": d["계산 시간(s)"].sum()})
l, r = st.columns(2)
yf = ",.2f" if minutes else ",.1f"
for col, key, ttl in ((l, "makespan 합계(s)", f"makespan 합계 ({U}, {kind})"), (r, "계산 시간 합계(s)", f"계산 시간 합계 ({U}, {kind})")):
    ys = [h[key] / K for h in hist]
    f = go.Figure(go.Scatter(x=[h["기록"] for h in hist], y=ys, mode="lines+markers+text",
                             line=dict(color=P["series"][0]), marker=dict(size=9, line=dict(width=2, color=P["surface"])),
                             text=["" for _ in hist[:-1]] + [f"{ys[-1]:{yf}}"], textposition="top center",
                             textfont=dict(color=P["ink"]), hovertemplate=f"%{{x}}<br>%{{y:{yf}}} {U}<extra></extra>"))
    style(f, height=260, legend=False, title=ttl)
    pad = (max(ys) - min(ys)) * 0.2 or max(ys) * 0.02    # 맨 위·아래 점의 숫자가 잘리지 않게
    f.update_yaxes(range=[min(ys) - pad, max(ys) + pad])
    with col:
        chart(f)

with st.expander("채점 기준 (채점기 v1.0.2)"):
    st.markdown(f"- 겹침 점수(IoU: 겹친 넓이 ÷ 목표와 쌓은 곳을 합친 넓이) **{IOU_MIN:.0%} 이상**, 층마다와 전체 모두\n"
                f"- 덮은 비율(목표 중 비드가 덮은 비율) **{COVER_MIN:.0%} 이상**, 넘친 비율(목표 밖에 쌓인 비율) **{OVER_MAX:.0%} 이하**\n"
                "- 로봇 팔끼리 거리 250 mm 초과, 용접봉 끝끼리 200 mm 초과(0.1초마다 검사), 충돌 0\n"
                "- 쌓는 속도 8 mm/s ± 10%, 이동 속도 165 mm/s 이하")

st.subheader("묶음별 최근 실험")
idx = eval_index()
if idx.empty:
    st.info("runs/evals 에 모은 실험이 없습니다(tools/collect_evals.py).")
else:
    rows = []
    for s, g in idx.groupby("set", sort=False):
        e = g.sort_values("name").iloc[-1]
        t = run_table(e["name"], e["set_dir"])
        bb = t["이론상 최소(s)"].sum()
        rows.append({"묶음": e["set_label"], "실험": e["exp_label"], "설명": e["desc"], "통과": f"{(t['통과'] == 'PASS').sum()} / {len(t)}",
                     f"makespan 합계({U})": t["makespan(s)"].sum() / K,
                     "이론상 최소의 몇 배": t["makespan(s)"].sum() / bb if bb else None})
    st.dataframe(rows, hide_index=True, width="stretch",
                 column_config={f"makespan 합계({U})": st.column_config.NumberColumn(format=NF),
                                "이론상 최소의 몇 배": st.column_config.NumberColumn(format="%.2f")})
