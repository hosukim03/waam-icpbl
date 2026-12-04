"""대시보드가 읽는 자료: runs/(tools/collect_evals.py 가 모은 평가·계산 시간 기록), results/(공식 측정 CSV), data/(형상)."""
import json
import re
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
SET_NAMES = {"tests": "공개 6", "check1010_v102": "연습 1", "novel1027": "연습 2", "parts1126": "연습 3",
             "formula1128": "연습 4"}
SET_NOTE = {"tests": "교수님이 공개한 형상 6개(채점 대상과 같은 종류)",
            "check1010_v102": "우리 생성기의 21종류를 하나씩(21개), 후보 계획을 정할 때 결과를 본 연습용",
            "novel1027": "21종류와 다른 방식으로 만든 형상 21개(처음 보는 종류)",
            "parts1126": "실제 부품을 본뜬 형상 21개(연습 1·2와 다른 방식, 처음 보는 종류)",
            "formula1128": "3D 공간에서 수식으로 정한 모양 21개(수식 3D 격자·녹여 붙인 덩어리·휘감아 올라가는 관 7개씩, "
                           "연습 1·2·3과 다른 방식)"}
# 대시보드에서 숨기는 묶음(2026-11-25): fresh1027 은 연습 1 과 같은 생성기에 시드만 바꾼 묶음이라 이름만 늘려
# 헷갈리게 해서 뺀다. 자료(runs/evals, data/)는 그대로 둔다.
HIDDEN_SETS = {"fresh1027"}
# 기록 이름·설명에 남은 옛 묶음 이름 → 화면 이름(자료 파일은 그대로 두고 보일 때만 바꾼다)
OLD_SET_WORDS = [("새 방식 21개", "연습 2(21개)"), ("새방식", "연습2"), ("새 방식", "연습 2"), ("연습 21개", "연습 1(21개)")]


def rename_sets(text: str) -> str:
    for a, b in OLD_SET_WORDS:
        text = text.replace(a, b)
    return text


# 실험 화면 이름(2026-11-25): 기록 폴더 이름(날짜 + 그날 순서 + 줄임말)은 그대로 두고, 한 순서대로 번호를 붙여
# '실험 N · 무엇을 바꿨나'로 보인다. 여기 없는 새 실험은 폴더 이름을 그대로 쓴다.
EXP_TITLES = {"1027a_80mm": "80 mm 조각 후보 더함", "1027b_fix": "점수 계산을 채점기와 맞춤",
              "1027c_adapt": "벽 두께 맞춤 경로 더함", "1028a_ls4": "국소 탐색 층마다 4번",
              "1028b_ls2": "국소 탐색 층마다 2번", "1110a_ls2_adapt뺌": "벽 두께 맞춤 경로 뺌",
              "1126a_모서리밀기": "모서리 밀기 더함", "1130c_코랩": "160·220 mm 일반 기준(코랩)",
              "1130d_이음끄기_코랩": "빈 곳 이음 끄기 · 160·220 mm(코랩)",
              "1130e_봉인": "봉인 형상 21개 첫 평가 · 160·220 mm(노트북)"}
# 계산 시간 측정 기록 화면 이름(2026-11-25): 로그 파일 이름은 그대로 두고, 잰 순서(날짜, 같은 날은 모은 순서)대로
# 번호를 붙여 '측정 N · 무엇을 쟀나 (묶음)'으로 보인다. 여기 없는 새 기록은 파일 이름을 쓴다.
TIMING_TITLES = {"1027_공개_지금_A_B": "80 mm 조각 후보 비교", "1027_공개_B_고치기전후": "점수 계산 고치기 전후",
                 "1027_새방식_지금_B": "80 mm 조각 후보 비교", "1028_공개_국소탐색_횟수": "국소 탐색 횟수 비교",
                 "1124_공개_코랩": "코랩 첫 측정", "1126_연습3_노트북": "연습 3 첫 측정",
                 "1129_공개_코랩_길이비교": "조각 길이 비교(원래·80·120 mm)", "1129_연습1_코랩_80mm": "80 mm",
                 "1129_연습3_코랩_80mm": "80 mm", "1129_공개_코랩_원래대120": "원래 길이 대 120 mm(같은 안전장치)",
                 "1129_연습1_코랩_80대120": "80 mm 대 120 mm", "1129_연습1_코랩_원래대120": "원래 길이 대 120 mm(같은 안전장치)",
                 "1129_공개_코랩_원래대160": "원래 길이 대 160 mm(같은 안전장치)", "1130_연습2_코랩_원래": "원래 길이",
                 "1130_연습3_코랩_원래": "원래 길이", "1130_연습4_코랩_원래": "원래 길이",
                 "1130_공개_코랩_이음끄기": "빈 곳 이음 끄기", "1130_연습1_코랩_이음끄기": "빈 곳 이음 끄기",
                 "1130_연습2_코랩_이음끄기": "빈 곳 이음 끄기", "1130_연습3_코랩_이음끄기": "빈 곳 이음 끄기",
                 "1130_연습4_코랩_이음끄기": "빈 곳 이음 끄기"}
# 계산 시간 화면은 코랩에서 잰 줄만 보인다(2026-11-29 사용자 요청: 대시보드에서 코랩 아닌 기록 빼기). 노트북 기록 로그는
# runs/timing 에 그대로 있다. 방법 이름에 '코랩'이 들어간 줄만 쓰고, 그런 줄이 없는 기록은 목록에서 뺀다.
COLAB_WAY = re.compile(r"^\d+ \S*코랩\S*\s", re.M)
# 계획 화면 이름(2026-11-27): 풀이는 형상마다 후보 계획 몇 개를 짜 보고 makespan 이 가장 짧은
# 계획을 고른다(화면에서는 '설정' 대신 '계획'·'후보 계획'이라 부른다, 사용자 결정). 코드
# (src/portfolio.py: sp_=나선 경로, r=로봇 수, c=조각 mm, bal=일 양 고르게, m5=팔 여유 5 mm, a=두 로봇 방향 엇갈림,
# rp=아래층 경로 재사용, tuned=자동 탐색 값)는 처음 보는 사람이 못 읽어서 화면에는 이 이름을 쓴다. 모든 후보에 공통인
# 것(나선 경로, 2·3대의 팔 여유 5 mm, 2대의 방향 엇갈림)과 1대의 조각 길이는 뺐다. 여기 없는 새 코드는 코드 그대로 보인다.
# '일 양 고르게'(bal)도 2026-11-28 이름에서 뺐다(사용자 결정): 2대는 코드에서 늘 고르게 나누고 지금 후보의 3대도
# 그렇다. 대신 SETTING_NOTE 의 '로봇 N대'에 적었다(r3tuned 만 --no-balance 라 작업대를 똑같이 삼등분).
SETTING_NAMES = {"sp_r1c160": "로봇 1대", "sp_r1c160rp": "로봇 1대 · 아래층 경로 재사용",
                 "sp_r2c160m5a": "로봇 2대 · 160 mm씩 나눔", "sp_r2c80m5a": "로봇 2대 · 80 mm씩 나눔",
                 "sp_r2c160m5arp": "로봇 2대 · 160 mm씩 나눔 · 아래층 경로 재사용",
                 "sp_r3c220balm5rp": "로봇 3대 · 220 mm씩 나눔 · 아래층 경로 재사용",
                 "r3tuned": "로봇 3대 · 41.4 mm씩 나눔 · 숫자 자동 탐색"}
SETTING_NOTE = ("**계획**: 프로그램은 형상마다 계획을 몇 가지 짜 보고, 가장 빨리 끝나는 계획을 고릅니다. "
                "계획 이름에 나오는 말의 뜻:\n\n"
                "- **로봇 N대**: 로봇 몇 대가 나눠서 쌓는지. 여러 대면 로봇마다 맡는 양이 비슷해지게 구역을 나눔(숫자 자동 "
                "탐색 계획만 양과 상관없이 작업대를 똑같이 삼등분)\n"
                "- **N mm씩 나눔**: 로봇마다 맡은 구역의 길을 N mm 이하 조각으로 똑같이 잘라 한 조각씩 쌓음. 조각을 "
                "시작할 때마다 다른 로봇과 부딪히지 않는지 보고, 부딪힐 것 같으면 기다림(짧게 자를수록 자주 확인해서 덜 기다림)\n"
                "- **아래층 경로 재사용**: 바로 아래층에서 쓴 길이 이 층 모양에도 맞으면 새로 만들지 않고 그대로 씀\n"
                "- **숫자 자동 탐색**: 조각 길이(41.4 mm) 같은 숫자를 사람이 정하지 않고, 컴퓨터가 숫자 묶음을 10벌씩 뽑아 "
                "형상 30개로 시험하고 잘 된 3벌 근처로 범위를 좁혀 다시 뽑기를 5번 해서 찾은 것(사람이 정한 다른 계획은 "
                "160·220 mm처럼 딱 떨어지는 숫자)")


def setting_name(code) -> str:
    """계획 코드 → 화면 이름. 모르는 코드는 그대로."""
    return SETTING_NAMES.get(code, code) if isinstance(code, str) else ""
# 형상 칸에 보일 모양 이름(2026-11-25): 형상을 만든 설정(data/<묶음>/<형상>/desc.txt)의 영어 낱말 → 한국어. 이름은
# 생성기에 적힌 것을 따른다(연습 1: tools/make_jobs_diverse.py 머리말, 연습 2·3·4: tools/make_jobs_novel.py·make_jobs_parts.py·
# make_jobs_formula.py 의 KO).
SHAPE_KO = {"line": "막대", "ring": "원형 벽", "rect": "사각 벽", "block": "작은 속찬 덩어리", "wave": "물결선",
            "hexgrid": "벌집", "trigrid": "삼각 격자", "sqgrid": "사각 격자", "spiral": "나선", "truss": "삼각 트러스",
            "islands": "떨어진 섬 여러 개", "star": "별 모양 벽", "plate": "판+기둥", "vase": "비틀린 꽃병",
            "bracket": "L자+보강판", "gear": "톱니바퀴", "impeller": "임펠러(날개바퀴)", "letters": "속찬 글자",
            "flange": "구멍 뚫린 원판", "slotplate": "긴 홈·구멍 판",
            "blob": "둥근 덩어리", "shell": "무작위 윤곽 벽", "tree": "갈라지는 벽", "cells": "불규칙 칸막이",
            "polywall": "꺾인 벽", "bars": "막대 조합 부품", "twins": "합쳐지거나 갈라지는 덩어리",
            "holey": "구멍이 생겼다 사라지는 덩어리",
            "panel": "보강재 붙은 패널", "column": "H형강 기둥", "pipe": "플랜지 관", "reducer": "지름이 바뀌는 관",
            "nozzle": "노즐", "housing": "상자형 하우징", "wheel": "바퀴(풀리)", "conrod": "커넥팅 로드",
            "spanner": "스패너", "blade": "터빈 날개", "manifold": "유압 블록", "heatsink": "방열판",
            "cylinder": "보강 원통", "facade": "창 뚫린 벽",
            "lattice": "수식 3D 격자", "blobs": "녹여 붙인 덩어리", "helix": "휘감아 올라가는 관"}
# 공개 6개는 만든 설정 파일이 없어, 이 형상들을 본떠 만든 연습 1 종류의 이름을 쓴다(make_jobs_diverse.py 머리말)
PUBLIC_KO = {"01": "벌집", "02": "나선", "03": "삼각 트러스", "04": "판+기둥", "05": "비틀린 꽃병", "06": "L자+보강판"}
LEVELS = ("쉬움", "중간", "어려움")


def shape_name(desc: str, set_name: str = "", shape: str = "") -> str:
    """형상을 만든 설정(desc.txt) → 짧은 한국어 모양 이름. 아는 낱말이 없으면 빈 문자열."""
    if set_name == "tests":
        return PUBLIC_KO.get(shape, "")
    words = desc.split()
    for i, w in enumerate(words):
        kind, _, extra = w.partition("/")
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if kind == "flare" and extra in SHAPE_KO:              # flare/<바탕 모양> 넓어짐|좁아짐
            way = {"넓어짐": "위로 넓어지는", "좁아짐": "위로 좁아지는"}.get(nxt, "넓어지거나 좁아지는")
            return f"{way} {SHAPE_KO[extra]}"
        if kind == "twins" and extra in ("합쳐짐", "갈라짐"):    # twins/합쳐짐|갈라짐 벽|속참
            return f"위로 가며 {'합쳐지는' if extra == '합쳐짐' else '갈라지는'} 덩어리"
        if kind == "heatsink" and extra in ("fins", "pins"):     # heatsink/fins|pins (연습 3)
            return f"{'지느러미' if extra == 'fins' else '핀'} 방열판"
        if kind in SHAPE_KO:
            return SHAPE_KO[kind]
    return ""


# 채점기 v1.0.2 기준
IOU_MIN, COVER_MIN, OVER_MAX = 0.98, 0.98, 0.03


def set_label(set_dir: str) -> str:
    name = Path(set_dir).name
    return SET_NAMES.get(name, name)


@st.cache_data(ttl=30)
def eval_index() -> pd.DataFrame:
    p = RUNS / "evals" / "index.json"
    rows = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["set"] = df["set_dir"].map(lambda s: Path(s).name)
    df = df[~df["set"].isin(HIDDEN_SETS)].copy()
    df["set_label"] = df["set_dir"].map(set_label)
    df["desc"] = df["desc"].fillna("").map(rename_sets)
    df["exp"] = df["name"].map(lambda s: s.split("/")[0])
    num = {x: i + 1 for i, x in enumerate(sorted(df["exp"].unique()))}   # 폴더 이름이 날짜로 시작해 이름순 = 한 순서
    df["exp_label"] = df["exp"].map(lambda x: f"실험 {num[x]} · {EXP_TITLES.get(x, x)}")
    return df.sort_values(["exp", "set"])


def _solve(path: Path) -> dict:
    out = {"cands": {}, "best": None, "time": {}}
    for ln in path.read_text(encoding="utf-8").splitlines():
        f = ln.split("\t")
        if f[0] == "best":
            out["best"] = f[1]
        elif f[0] == "time":
            out["time"] = {k: float(v.rstrip("s")) for k, v in (x.split("=") for x in f[1].split())}
        elif f[0] not in ("features", "sample") and len(f) == 3:
            out["cands"][f[0]] = (float(f[1]) if f[1] else None, float(f[2]) if f[2] else None)
    return out


@st.cache_data(ttl=30)
def bounds(set_name: str) -> dict:
    p = RUNS / "evals" / "bounds" / f"{set_name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


@st.cache_data(ttl=30)
def shape_desc(set_dir: str) -> dict:
    d = ROOT / set_dir
    out = {}
    if d.exists():
        for job in sorted(p for p in d.iterdir() if p.is_dir()):
            f = job / "desc.txt"
            out[job.name] = f.read_text(encoding="utf-8").strip() if f.exists() else ""
    return out


def _eval_entry(name: str) -> dict:
    """runs/evals/index.json 에서 이름이 name 인 기록."""
    p = RUNS / "evals" / "index.json"
    for r in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else []):
        if r.get("name") == name:
            return r
    return {}


# 코랩 측정 로그 한 줄: '형상 방법 벽시계 X s makespan M 계획코드 rc=0 wall=W status=PASS coll=0 iou=0.99'
COLAB_LINE = re.compile(r"^(\d+) (\S+)\s+벽시계\s+([\d.]+) s\s+makespan ([\d.]+)\s+(\S+)(.*)$")


def colab_rows(log: str, way: str) -> dict:
    """코랩 측정 로그(runs/timing/<log>.log)에서 방법 이름이 way 인 줄 → {형상: 값들}. 코랩 채점은 판정·충돌·겹침
    점수만 로그에 남는다(덮은 비율·넘친 비율·실패 층은 없음). 계산 시간은 wall(프로그램 시작 포함)을 쓴다."""
    out = {}
    for ln in (RUNS / "timing" / f"{log}.log").read_text(encoding="utf-8").splitlines():
        m = COLAB_LINE.match(ln)
        if not m or m.group(2) != way:
            continue
        kv = dict(x.split("=", 1) for x in m.group(6).split() if "=" in x)
        out[m.group(1)] = {"makespan": float(m.group(4)), "plan": m.group(5),
                           "time": float(kv.get("wall", m.group(3))), "status": kv.get("status", "?"),
                           "coll": int(kv["coll"]) if "coll" in kv else None,
                           "iou": float(kv["iou"]) if "iou" in kv else float("nan")}
    return out


@st.cache_data(ttl=30)
def run_table(name: str, set_dir: str) -> pd.DataFrame:
    """실험 하나의 형상별 결과. 코랩 기록(index.json 의 colab_log)은 형상 폴더 대신 코랩 측정 로그에서 읽는다."""
    base = RUNS / "evals" / name
    set_name = Path(set_dir).name
    b = bounds(set_name)
    desc = shape_desc(set_dir)
    rows = []
    ent = _eval_entry(name)
    if ent.get("colab_log"):
        for k, v in sorted(colab_rows(ent["colab_log"], ent.get("colab_way", "코랩")).items()):
            dsc = desc.get(k, "")
            first = dsc.split()[0] if dsc.strip() else ""
            bb = b.get(k, {})
            ms = v["makespan"]
            rows.append({"형상": k, "모양": shape_name(dsc, set_name, k), "난이도": first if first in LEVELS else "",
                         "설명": dsc, "층수": bb.get("layers"),
                         "계획": setting_name(v["plan"]), "계획 코드": v["plan"],
                         "makespan(s)": ms, "통과": v["status"],
                         "겹침 점수(%)": 100 * v["iou"], "덮은 비율(%)": float("nan"), "넘친 비율(%)": float("nan"),
                         "실패 층": None, "충돌": v["coll"],
                         "이론상 최소(s)": bb.get("bound_s"), "최소의 몇 배": ms / bb["bound_s"] if bb.get("bound_s") else None,
                         "풀이 시간(s)": v["time"], "_cands": {}})
        return pd.DataFrame(rows)
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        dsc = desc.get(d.name, "")
        first = dsc.split()[0] if dsc.strip() else ""
        s = _solve(d / "solve.txt")
        sm = json.loads((d / "summary.json").read_text(encoding="utf-8")) if (d / "summary.json").exists() else {}
        sh = sm.get("shape", {})
        ms = float(sm["schedule"]["makespan_s"]) if sm else (s["cands"].get(s["best"], (None, None))[1] or float("nan"))
        bb = b.get(d.name, {})
        rows.append({"형상": d.name, "모양": shape_name(dsc, set_name, d.name), "난이도": first if first in LEVELS else "",
                     "설명": dsc, "층수": bb.get("layers"),
                     "계획": setting_name(s["best"]), "계획 코드": s["best"],
                     "makespan(s)": ms, "통과": sm.get("status", "?"),
                     "겹침 점수(%)": 100 * sh.get("iou", float("nan")), "덮은 비율(%)": 100 * sh.get("coverage", float("nan")),
                     "넘친 비율(%)": 100 * sh.get("overfill_ratio", float("nan")),
                     "실패 층": sh.get("failed_layer_count"), "충돌": sm.get("collision", {}).get("collision_event_count"),
                     "이론상 최소(s)": bb.get("bound_s"), "최소의 몇 배": ms / bb["bound_s"] if bb.get("bound_s") else None,
                     "풀이 시간(s)": s["time"].get("total"), "_cands": s["cands"]})
    return pd.DataFrame(rows)


@st.cache_data(ttl=30)
def layer_metrics(name: str, shape: str) -> pd.DataFrame:
    p = RUNS / "evals" / name / shape / "layer_metrics.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


@st.cache_data(ttl=30)
def timing_index() -> pd.DataFrame:
    p = RUNS / "timing" / "index.json"
    rows = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df[~df["set_dir"].map(lambda s: Path(s).name).isin(HIDDEN_SETS)]
        has_colab = lambda n: (RUNS / "timing" / f"{n}.log").exists() and bool(  # noqa: E731
            COLAB_WAY.search((RUNS / "timing" / f"{n}.log").read_text(encoding="utf-8")))
        df = df[df["name"].map(has_colab)]
        df = df.sort_values("date", kind="stable").reset_index(drop=True)   # 같은 날은 index.json 에 모은 순서
        df["num"] = df.index + 1
        df["set_label"] = df["set_dir"].map(set_label)
        # 화면에 보일 기록 이름(name 은 로그 파일 이름이라 그대로)
        df["label"] = [f"측정 {n} · {TIMING_TITLES.get(x, rename_sets(x))} ({s})"
                       for n, x, s in zip(df["num"], df["name"], df["set_label"])]
        df["desc"] = df["desc"].fillna("").map(rename_sets)
    return df


# 측정 로그에 적힌 방법 이름 → 화면에 보일 이름
WAY_NAMES = {"now": "지금", "A": "A (80 mm 더함)", "B": "B (160→80 mm)", "old": "고치기 전", "new": "고친 뒤",
             "before": "adapt 넣기 전", "adapt": "adapt 넣은 뒤",
             "끔": "국소 탐색 끔", "ls1": "층마다 1번", "ls2": "층마다 2번", "ls4": "층마다 4번",
             "노트북": "노트북 코어 1개", "코랩": "코랩 무료 CPU",
             "코랩원래": "코랩 · 원래 길이", "코랩80": "코랩 · 80 mm", "코랩120": "코랩 · 120 mm", "코랩160": "코랩 · 160 mm"}
COLAB_LIMIT_S = 300.0   # 최종 테스트: 코랩에서 형상 하나당 5분


@st.cache_data(ttl=30)
def timing_table(name: str) -> pd.DataFrame:
    p = RUNS / "timing" / f"{name}.log"
    rows = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\d+) (\S+)\s+벽시계\s+([\d.]+) s\s+makespan ([\d.]+)\s+(\S+)", ln)
        if m and "코랩" in m.group(2):                  # 코랩에서 잰 줄만(위 COLAB_WAY)
            # 국소 탐색을 쓴 줄은 'after=… used=1' 이 실제 makespan 이다(makespan 칸은 국소 탐색 전 값)
            a = re.search(r"after=([\d.]+) used=1", ln)
            # 코랩 노트북 기록의 wall= 은 노트북 표의 계산 시간(프로그램 시작 포함, 공식 결과 화면과 같은 값)이라 있으면 쓴다
            w = re.search(r"\bwall=([\d.]+)", ln)
            rows.append({"형상": m.group(1), "방법": WAY_NAMES.get(m.group(2), m.group(2)),
                         "계산 시간(s)": float(w.group(1) if w else m.group(3)),
                         "makespan(s)": float(a.group(1) if a else m.group(4)), "계획": m.group(5)})
    return pd.DataFrame(rows)


@st.cache_data(ttl=30)
def official_reports() -> list[Path]:
    """공식 측정 기록(최신이 먼저): 코랩 무료 CPU(report_public_<날짜_시각>_colab.csv, 최종 테스트와 같은 환경)만.
    노트북 코어 1개 기록(report_public_*_1core.csv, tools/report_public.py --cpus 2)은 results/ 에 그대로 있지만
    화면에는 보이지 않는다(2026-11-29 사용자 요청: 대시보드에서 코랩 아닌 기록 빼기)."""
    return sorted((ROOT / "results").glob("report_public_*_colab.csv"), key=report_stamp, reverse=True)


def report_stamp(p: Path) -> str:
    """'20261129_1025' 처럼 잰 날짜·시각."""
    return p.stem.replace("report_public_", "").rsplit("_", 1)[0]


def report_kind(p: Path) -> str:
    return "코랩" if p.stem.endswith("_colab") else "코어 1개"


def report_note(p: Path) -> str:
    """기록 옆의 설명 파일(같은 이름 .txt): 코드 버전, 조각 길이, 판정을 어떻게 얻었는지 등."""
    n = p.with_suffix(".txt")
    return n.read_text(encoding="utf-8").strip() if n.exists() else ""


def report_chunk(p: Path) -> str:
    """설명 파일에 적힌 조각 길이('원래 길이' 또는 '160 mm' 등, 모르면 ''). 화면은 원래 길이(코드 기본값) 기록을 먼저 보인다."""
    m = re.search(r"조각 (원래 길이|\d+ mm)", report_note(p))
    return m.group(1) if m else ""


def read_report(p: Path) -> pd.DataFrame:
    df = pd.read_csv(p, encoding="utf-8-sig", dtype={"model": str})
    return df.rename(columns={"model": "모델", "makespan_s": "makespan(s)", "gen_s": "계산 시간(s)", "status": "통과",
                              "collisions": "충돌", "iou": "겹침 점수"})


# ---------------------------------------------------------------- 움직임 그림(궤적을 층마다 나누기)
PARK_R = 900.0      # 주차점: 베이스 방향으로 작업대 중심에서 이만큼(src/schedule_v1.PARK_R)
WAIT_MIN = 1.0      # 이보다 짧은 기다림은 그림에 표시하지 않는다(s)


def traj_shapes(name: str) -> list[str]:
    """궤적을 같이 모은(collect_evals --traj) 형상들."""
    base = RUNS / "evals" / name
    return sorted(p.name for p in base.iterdir() if (p / "trajectory.csv.gz").exists()) if base.exists() else []


@st.cache_data(ttl=600, max_entries=6, show_spinner="궤적을 층마다 나누는 중…")
def motion(name: str, shape: str, set_dir: str) -> dict | None:
    """궤적의 구간(행 i → i+1)을 로봇·층·종류로 나눈다. 종류: D 쌓기, T 이동하기, W 기다리기, E 층 끝 기다리기.
    층은 쌓는 높이(z)로 정하고, 쌓지 않는 구간은 그 로봇이 다음에 쌓는 층에 넣는다. 다만 한 층의 마지막 쌓기 바로 뒤에
    이어지는 기다림은 다른 로봇이 그 층을 끝내기를 기다리는 시간이라 앞 층의 '층 끝 기다림'(E)으로 둔다.
    로봇이 그 층에서 쌓지 않으면(2대 계획의 세 번째 로봇 등) 시간으로 층을 정한다."""
    import numpy as np
    import yaml
    d = RUNS / "evals" / name / shape
    p = d / "trajectory.csv.gz"
    if not p.exists():
        return None
    cfg_p = d / "config.yaml" if (d / "config.yaml").exists() else ROOT / set_dir / shape / "config.yaml"
    cfg = yaml.safe_load(cfg_p.read_text(encoding="utf-8"))
    df = pd.read_csv(p)
    zs = np.round(df.loc[df["mode"] == "D", "z_mm"].to_numpy(), 3)
    levels = np.unique(zs)
    rows = []
    for rid, g in df.groupby("robot_id", sort=True):
        t, x, y, z = (g[c].to_numpy(float) for c in ("time_s", "x_mm", "y_mm", "z_mm"))
        m = g["mode"].to_numpy(str)
        n = len(t) - 1
        if n <= 0:
            continue
        sm = m[:-1].copy()
        isd = sm == "D"
        lay = np.full(n, -1)
        lay[isd] = np.searchsorted(levels, np.round(z[:-1][isd], 3))
        di = np.nonzero(isd)[0]
        if len(di):
            pos = np.searchsorted(di, np.arange(n))
            nxt, prv = di[np.minimum(pos, len(di) - 1)], di[np.maximum(pos - 1, 0)]
            lay[~isd] = lay[nxt][~isd]
            run = False                                   # 마지막 쌓기 바로 뒤의 기다림 줄
            for i in range(n):
                if isd[i]:
                    run = True
                    continue
                if run and sm[i] == "W" and pos[i] > 0 and lay[nxt[i]] != lay[prv[i]]:
                    sm[i], lay[i] = "E", lay[prv[i]]
                else:
                    run = False
        rows.append(pd.DataFrame({"robot": rid, "layer": lay, "kind": sm, "t0": t[:-1], "t1": t[1:],
                                  "x0": x[:-1], "y0": y[:-1], "x1": x[1:], "y1": y[1:]}))
    seg = pd.concat(rows, ignore_index=True)
    seg = seg[seg["t1"] > seg["t0"]]
    # 쌓지 않는 로봇의 구간: 층마다 쌓는 로봇들이 그 층을 시작한 시각으로 나눈다
    starts = seg[seg["layer"] >= 0].groupby("layer")["t0"].min().sort_index()
    miss = seg["layer"] < 0
    if miss.any() and len(starts):
        seg.loc[miss, "layer"] = np.maximum(np.searchsorted(starts.to_numpy(), seg.loc[miss, "t0"].to_numpy(),
                                                            side="right") - 1, 0)
    robots = []
    for r in sorted(cfg["robots"], key=lambda r: r["id"]):
        b = np.asarray(r["base_xyz_mm"][:2], float)
        robots.append({"id": r["id"], "base": b.tolist(), "park": (b / np.linalg.norm(b) * PARK_R).tolist(),
                       "reach": float(r["xy_reach_radius_mm"])})
    span = seg.groupby("layer").agg(t0=("t0", "min"), t1=("t1", "max"))
    return {"seg": seg, "robots": robots, "n": len(levels), "span": span,
            "work_r": float(cfg.get("workspace", {}).get("radius_mm", 700.0))}


@st.cache_data(ttl=600, max_entries=4, show_spinner="3D 재생 자료를 만드는 중…")
def timeline3d(name: str, shape: str, set_dir: str, tol: float = 5.0) -> dict | None:
    """3D 시간 재생용 자료. 로봇마다 1초 간격의 토치 위치와 그 순간 동작(0 쌓기, 1 이동, 2 기다리기, 3 끝남),
    쌓은 선의 꼭짓점(tol mm 간격으로 줄임, 끊긴 곳은 None, 시각은 앞 꼭짓점과 같게 두어 늘 커지게),
    층마다 그 로봇의 첫 꼭짓점 번호, 층이 시작하는 시각(그 높이에서 처음 쌓은 시각)."""
    import numpy as np
    import yaml
    d = RUNS / "evals" / name / shape
    p = d / "trajectory.csv.gz"
    if not p.exists():
        return None
    cfg_p = d / "config.yaml" if (d / "config.yaml").exists() else ROOT / set_dir / shape / "config.yaml"
    cfg = yaml.safe_load(cfg_p.read_text(encoding="utf-8"))
    df = pd.read_csv(p)
    T = float(df["time_s"].max())
    ts = np.arange(0.0, np.ceil(T) + 1.0, 1.0)
    dep = df[df["mode"] == "D"]
    levels = np.unique(np.round(dep["z_mm"].to_numpy(), 3))
    zr = np.round(dep["z_mm"].to_numpy(), 3)
    starts = [float(dep["time_s"].to_numpy()[zr == z0].min()) for z0 in levels]
    code = {"D": 0, "T": 1, "W": 2}
    out, zmax = [], float(df["z_mm"].max())
    for r in sorted(cfg["robots"], key=lambda r: r["id"]):
        g = df[df["robot_id"] == r["id"]]
        t, x, y, z = (g[c].to_numpy(float) for c in ("time_s", "x_mm", "y_mm", "z_mm"))
        m = g["mode"].to_numpy(str)
        k = np.searchsorted(t, ts, side="right") - 1
        mc = np.array([code.get(v, 2) for v in m])
        mode = np.where(k >= len(t) - 1, 3, mc[np.clip(k, 0, len(t) - 1)])
        mode = np.where(k < 0, 2, mode)
        pos = [np.round(np.interp(ts, t, a), 1).tolist() for a in (x, y, z)]
        vt, vx, vy, vz, vzz = [], [], [], [], []
        di = np.nonzero(m[:-1] == "D")[0]
        if len(di):
            for run in np.split(di, np.nonzero(np.diff(di) != 1)[0] + 1):
                ii = np.r_[run, run[-1] + 1]
                keep, lx, ly = [], None, None
                for j, q in enumerate(ii):
                    if lx is None or j == len(ii) - 1 or np.hypot(x[q] - lx, y[q] - ly) >= tol:
                        keep.append(q)
                        lx, ly = x[q], y[q]
                vt += [round(float(t[q]), 2) for q in keep] + [round(float(t[keep[-1]]), 2)]
                vx += [round(float(x[q]), 1) for q in keep] + [None]
                vy += [round(float(y[q]), 1) for q in keep] + [None]
                vz += [round(float(z[q]), 2) for q in keep] + [None]
                vzz += [float(z[q]) for q in keep] + [float(z[keep[-1]])]
        vzz = np.round(np.asarray(vzz, float), 3)
        first = np.searchsorted(vzz, levels, side="left").tolist() if len(vzz) else [0] * len(levels)
        out.append({"id": r["id"], "base": [float(v) for v in r["base_xyz_mm"]], "x": pos[0], "y": pos[1], "z": pos[2],
                    "m": mode.tolist(), "vt": vt, "vx": vx, "vy": vy, "vz": vz, "first": first})
    return {"T": T, "robots": out, "levels": levels.tolist(), "starts": starts, "zmax": zmax,
            "work_r": float(cfg.get("workspace", {}).get("radius_mm", 700.0))}


def _thin(xs, ys, hs, tol=3.0):
    """이어진 선에서 앞 점과 tol(mm) 안인 점은 빼고 0.1 mm·0.1 s 로 반올림한다(끝점·끊긴 곳은 남김). 재생 그림을 가볍게."""
    ox, oy, oh = [], [], []
    last = None
    for i, (x, y, h) in enumerate(zip(xs, ys, hs)):
        end = i + 1 == len(xs) or xs[i + 1] is None
        if x is None or last is None or end or (x - last[0]) ** 2 + (y - last[1]) ** 2 >= tol * tol:
            ox.append(None if x is None else round(x, 1)); oy.append(None if y is None else round(y, 1))
            oh.append(None if h is None else round(h, 1))
            last = None if x is None else (x, y)
    return ox, oy, oh


def layer_view(seg: pd.DataFrame, robots: list, t0: float, thin: bool = False) -> list[dict]:
    """한 층의 구간(seg)을 로봇마다 그림용으로: 쌓은 선 D, 옮긴 길 T, 기다린 곳 W, 층 끝 기다림 E, 비켜선 곳 K, 시간 합."""
    import numpy as np
    out = []
    for r in robots:
        gr = seg[seg["robot"] == r["id"]]
        dt = (gr["t1"] - gr["t0"]).to_numpy()
        kind = gr["kind"].to_numpy()
        v = {"id": r["id"], "sum": {k: float(dt[kind == k].sum()) for k in "DTWE"}}
        for k in "DT":
            xs, ys, hs, prev = [], [], [], None
            sel = gr[gr["kind"] == k]
            for x0, y0, x1, y1, a, b in sel[["x0", "y0", "x1", "y1", "t0", "t1"]].itertuples(index=False):
                if k == "T" and (x1 - x0) ** 2 + (y1 - y0) ** 2 < 0.25:      # 제자리에서 오르내리기만
                    continue
                if prev is None or k == "T" or abs(prev[0] - x0) > 1e-6 or abs(prev[1] - y0) > 1e-6:
                    if xs:
                        xs.append(None); ys.append(None); hs.append(None)
                    xs.append(x0); ys.append(y0); hs.append(a - t0)
                xs.append(x1); ys.append(y1); hs.append(b - t0)
                prev = (x1, y1)
            v[k] = _thin(xs, ys, hs, tol=3.0 if k == "D" else 0.0) if thin else (xs, ys, hs)   # 재생용은 0.1 mm 로 반올림
        busy = v["sum"]["D"] > 0
        w = gr[(gr["kind"] == "W") & ((gr["t1"] - gr["t0"]) >= WAIT_MIN)] if busy else gr.iloc[:0]
        v["W"] = (w["x0"].tolist(), w["y0"].tolist(), (w["t1"] - w["t0"]).tolist(), (w["t0"] - t0).tolist())
        e = gr[gr["kind"] == "E"] if busy else gr.iloc[:0]
        v["E"] = (e["x0"].tolist(), e["y0"].tolist(), (e["t1"] - e["t0"]).tolist())
        pk = gr[(gr["kind"] == "T") & (np.hypot(gr["x1"] - r["park"][0], gr["y1"] - r["park"][1]) < 1.0)]
        v["K"] = (pk["x1"].tolist(), pk["y1"].tolist(), (pk["t1"] - t0).tolist())
        v["n_wait"], v["n_park"] = len(v["W"][0]), len(v["K"][0])
        out.append(v)
    return out


@st.cache_data(ttl=600, max_entries=4, show_spinner="층마다 그림을 만드는 중…")
def layer_frames(name: str, shape: str, set_dir: str) -> list[list[dict]] | None:
    """재생용: 모든 층의 layer_view(쌓은 선은 3 mm 간격으로 줄임)."""
    M = motion(name, shape, set_dir)
    if M is None:
        return None
    seg, span = M["seg"], M["span"]
    return [layer_view(seg[seg["layer"] == L], M["robots"], float(span.loc[L, "t0"]), thin=True)
            if L in span.index else [] for L in range(M["n"])]


# ---------------------------------------------------------------- 층별 점검: 형상에서 보기(tools/shape_diff.py 가 만든 layer_shapes.zip)
VENV_PY = ROOT / "WAAM_Validator" / ".venv" / "Scripts" / "python.exe"


def shape_view_path(name: str, shape: str) -> Path:
    return RUNS / "evals" / name / shape / "layer_shapes.zip"


@st.cache_data(ttl=600, max_entries=8, show_spinner=False)
def shape_view(name: str, shape: str, mtime: float) -> dict | None:
    """층마다 점수·넓이·큰 조각 목록·3D 용 빈틈/넘침 삼각형·기준 미달 층 테두리(mtime 은 다시 만들면 캐시를 새로 읽게)."""
    import zipfile
    p = shape_view_path(name, shape)
    if not p.exists():
        return None
    with zipfile.ZipFile(p) as z:
        return json.loads(z.read("summary.json"))


@st.cache_data(ttl=600, max_entries=24, show_spinner=False)
def shape_view_layer(name: str, shape: str, layer: int, mtime: float) -> dict | None:
    """층 하나의 단면 그림: 목표 단면·쌓인 면·빈틈·넘침(고리는 [x0, y0, x1, y1, …])·불 켜고 지나간 길."""
    import zipfile
    with zipfile.ZipFile(shape_view_path(name, shape)) as z:
        try:
            return json.loads(z.read(f"L{layer:04d}.json"))
        except KeyError:
            return None


@st.cache_data(ttl=3600, max_entries=8, show_spinner="형상(STL)을 읽는 중…")
def target_mesh(set_dir: str, shape: str) -> dict | None:
    """목표 STL → 꼭짓점 x, y, z 와 삼각형 꼭짓점 번호 i, j, k (이진·글자 STL 모두)."""
    import numpy as np
    p = ROOT / set_dir / shape / "target.stl"
    if not p.exists():
        return None
    raw = p.read_bytes()
    n = int.from_bytes(raw[80:84], "little") if len(raw) >= 84 else -1
    if len(raw) == 84 + 50 * n:
        rec = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
        v = rec["v"].reshape(-1, 3).astype(float)
    else:
        v = np.array(re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", raw.decode("utf-8", "ignore")), float)
    u, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    return {"x": u[:, 0], "y": u[:, 1], "z": u[:, 2], "i": f[:, 0], "j": f[:, 1], "k": f[:, 2]}


def make_shape_view(name: str, set_dir: str, shape: str) -> tuple[bool, str]:
    """tools/shape_diff.py 를 WAAM venv 파이썬으로 돌려 layer_shapes.zip 을 만든다(채점기 함수가 그 venv 에 있다)."""
    import subprocess
    cmd = [str(VENV_PY), "-X", "utf8", str(ROOT / "tools" / "shape_diff.py"), name, set_dir, shape, "--force"]
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    except (OSError, subprocess.TimeoutExpired) as ex:
        return False, str(ex)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[-800:]
