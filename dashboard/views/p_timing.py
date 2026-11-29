import plotly.graph_objects as go
import streamlit as st

from data import COLAB_LIMIT_S, timing_index, timing_table
from theme import chart, header, pal, style

header("계산 시간 (코랩)",
       "최종 테스트와 같은 코랩 무료 CPU에서 잰 형상별 계산 시간입니다(코랩 노트북 표의 값, 프로그램 시작 포함). "
       "코랩 빠르기는 그날그날 달라서 비교는 한 기록 안에서만 합니다. 한도는 형상 하나당 5분입니다.")
idx = timing_index()
if idx.empty:
    st.info("runs/timing 에 모은 측정 기록이 없습니다(tools/collect_evals.py timing).")
    st.stop()
P = pal()
recs = idx.sort_values("num").to_dict("records")
e = st.selectbox("측정 기록", recs, index=len(recs) - 1, format_func=lambda r: r["label"])
st.caption(e["desc"])
t = timing_table(e["name"])
if t.empty:
    st.warning("기록을 읽지 못했습니다.")
    st.stop()
ways = list(dict.fromkeys(t["방법"]))[:3]                 # 색 세 칸까지만(검증한 범위)
t = t[t["방법"].isin(ways)]
tot = t.groupby("방법", sort=False)[["계산 시간(s)", "makespan(s)"]].sum().reindex(ways)
c = st.columns(max(len(ways), 3))
for i, w in enumerate(ways):
    d = None if i == 0 else f"{(tot.loc[w, '계산 시간(s)'] / tot.loc[ways[0], '계산 시간(s)'] - 1) * 100:+.1f}%"
    c[i].metric(f"{w} · 계산 시간 합계", f"{tot.loc[w, '계산 시간(s)']:,.1f} s", d, delta_color="inverse", border=True,
                help=f"makespan 합계 {tot.loc[w, 'makespan(s)']:,.1f} s" + ("" if i == 0 else f" · 첫 방법({ways[0]}) 대비"))
fig = go.Figure()
for i, w in enumerate(ways):
    d = t[t["방법"] == w]
    fig.add_bar(x=d["형상"], y=d["계산 시간(s)"], name=w, marker_color=P["series"][i],
                hovertemplate=f"{w}<br>형상 %{{x}}: %{{y:.1f}} s<extra></extra>")
fig.add_hline(y=COLAB_LIMIT_S, line_dash="dash", line_color=P["critical"], line_width=1,
              annotation_text=f"최종 테스트 한도 {COLAB_LIMIT_S:.0f} s (코랩, 형상마다 5분)",
              annotation_font_color=P["critical"], annotation_position="top left")
style(fig, height=380, legend=True, title=f"형상별 계산 시간 (s) · {e['set_label']}")
fig.update_xaxes(type="category", showgrid=False)
chart(fig)
over = t[t["계산 시간(s)"] > COLAB_LIMIT_S]
if over.empty:
    st.caption(f"⏱ 모든 형상이 {COLAB_LIMIT_S:.0f} s(5분) 안입니다.")
else:
    st.markdown(f"⛔ **{COLAB_LIMIT_S:.0f} s(5분)을 넘은 형상**: " +
                ", ".join(f"{r['방법']} {r['형상']}번 {r['계산 시간(s)']:.1f} s" for _, r in over.iterrows()))

# makespan 비교: 방법별 합계와, 형상마다 첫 방법 대비 몇 % 짧거나 긴지(0 을 기준으로 위아래 막대). 형상마다 makespan
# 크기가 수십 배 달라(연습 1: 1천–9만 s) 값 그대로 막대로 그리면 작은 형상이 안 보여서 % 차이로 그린다(사용자 결정)
st.subheader("makespan 비교")
c2 = st.columns(max(len(ways), 3))
for i, w in enumerate(ways):
    d = None if i == 0 else f"{(tot.loc[w, 'makespan(s)'] / tot.loc[ways[0], 'makespan(s)'] - 1) * 100:+.2f}%"
    c2[i].metric(f"{w} · makespan 합계", f"{tot.loc[w, 'makespan(s)']:,.1f} s", d, delta_color="inverse", border=True,
                 help=None if i == 0 else f"첫 방법({ways[0]}) 대비")
if len(ways) > 1:
    base_mk = t[t["방법"] == ways[0]].set_index("형상")["makespan(s)"]
    fig2 = go.Figure()
    for i, w in enumerate(ways[1:], start=1):
        dm = t[t["방법"] == w].set_index("형상")["makespan(s)"]
        pct = (dm / base_mk.reindex(dm.index) - 1) * 100
        fig2.add_bar(x=list(pct.index), y=list(pct.values), name=w, marker_color=P["series"][i],
                     hovertemplate=f"{w}<br>형상 %{{x}}: %{{y:+.2f}}%<extra></extra>")
    fig2.add_hline(y=0, line_color=P["axis"], line_width=1)
    style(fig2, height=320, legend=True, title=f"형상별 makespan 차이 (%, {ways[0]} 대비 · 아래로 = 더 짧음)")
    fig2.update_xaxes(type="category", showgrid=False)
    chart(fig2)
    better = {w: int(((t[t["방법"] == w].set_index("형상")["makespan(s)"] / base_mk - 1) < -1e-5).sum()) for w in ways[1:]}
    worse = {w: int(((t[t["방법"] == w].set_index("형상")["makespan(s)"] / base_mk - 1) > 1e-5).sum()) for w in ways[1:]}
    st.caption(" · ".join(f"{w}: {ways[0]}보다 짧은 형상 {better[w]}개, 긴 형상 {worse[w]}개" for w in ways[1:]))

pv = t.pivot_table(index="형상", columns="방법", values=["계산 시간(s)", "makespan(s)"], aggfunc="first")
pv.columns = [f"{b} {a}" for a, b in pv.columns]
pv = pv[[f"{w} 계산 시간(s)" for w in ways] + [f"{w} makespan(s)" for w in ways]].reset_index()
st.dataframe(pv, hide_index=True, width="stretch", height=35 * (len(pv) + 1) + 4,
             column_config={k: st.column_config.NumberColumn(format="%.1f") for k in pv.columns if k != "형상"})
