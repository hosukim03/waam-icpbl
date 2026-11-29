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
pv = t.pivot_table(index="형상", columns="방법", values=["계산 시간(s)", "makespan(s)"], aggfunc="first")
pv.columns = [f"{b} {a}" for a, b in pv.columns]
pv = pv[[f"{w} 계산 시간(s)" for w in ways] + [f"{w} makespan(s)" for w in ways]].reset_index()
st.dataframe(pv, hide_index=True, width="stretch", height=35 * (len(pv) + 1) + 4,
             column_config={k: st.column_config.NumberColumn(format="%.1f") for k in pv.columns if k != "형상"})
