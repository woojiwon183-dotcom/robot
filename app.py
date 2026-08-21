import streamlit as st
import pandas as pd
import json
import datetime
import plotly.express as px

# 1. 페이지 기본 설정
st.set_page_config(page_title="스마트 가계부 & 자산 알리미", layout="wide", page_icon="📊")

# 2. 카테고리 트리 및 기본 예산 정의
CATEGORY_TREE = {
    "수입": {"근로소득": ["월급", "각종수당"], "금융소득": ["주식"]},
    "지출": {
        "주거": ["월세", "관리비", "공과금"], "통신": ["휴대폰", "인터넷"],
        "교통": ["대중교통"], "식비": ["장보기", "배달/외식", "간식"],
        "생활": ["생필품", "의류"], "교육": ["학원", "도서"],
        "구독": ["OTT", "음악", "소프트웨어"], "취미·여가": ["게임", "운동", "영화", "공연"],
        "모임": ["친구", "데이트"], "경조사": ["결혼", "장례"],
        "여행비": ["여행비"], "기타": ["기타지출"]
    },
    "저축·투자": {"저축·투자": ["적금", "예금", "주식"]}
}

DEFAULT_INCOME = {"근로소득": 3000000, "금융소득": 500000}
DEFAULT_EXPENSE = {
    "주거": 400000, "통신": 80000, "교통": 100000, "식비": 500000,
    "생활": 200000, "교육": 150000, "구독": 30000, "취미·여가": 150000,
    "모임": 150000, "경조사": 100000, "여행비": 100000, "기타": 100000
}

# 3. 세션 상태(State) 초기화
if "transactions" not in st.session_state:
    st.session_state.transactions = []
if "income_budgets" not in st.session_state:
    st.session_state.income_budgets = DEFAULT_INCOME.copy()
if "expense_budgets" not in st.session_state:
    st.session_state.expense_budgets = DEFAULT_EXPENSE.copy()

# --- 상단 타이틀 & 백업 다운로드 ---
col_title, col_backup = st.columns([4, 1])
with col_title:
    st.title("📊 스마트 가계부 & 자산 알리미")
with col_backup:
    backup_data = {
        "transactions": st.session_state.transactions,
        "income_budgets": st.session_state.income_budgets,
        "expense_budgets": st.session_state.expense_budgets,
        "exportedAt": str(datetime.datetime.now())
    }
    st.download_button(
        label="💾 데이터 백업 (JSON)",
        data=json.dumps(backup_data, ensure_ascii=False, indent=2),
        file_name=f"가계부_데이터_{datetime.date.today()}.json",
        mime="application/json"
    )

# --- 탭 구성 ---
tab1, tab2, tab3 = st.tabs(["대시보드 & 등록", "📅 월별 요약", "📝 내역 조회 및 관리"])

# ==========================================
# [탭 1] 대시보드 & 등록
# ==========================================
with tab1:
    # 1. 예산 설정
    with st.expander("⚙️ 수입 / 지출 예산 설정"):
        col_inc, col_exp = st.columns(2)
        with col_inc:
            st.subheader("💵 수입 목표 설정")
            for k in st.session_state.income_budgets:
                st.session_state.income_budgets[k] = st.number_input(
                    f"{k} 목표 (원)", value=st.session_state.income_budgets[k], step=10000, key=f"inc_{k}"
                )
        with col_exp:
            st.subheader("💸 지출 한도 설정")
            for k in st.session_state.expense_budgets:
                st.session_state.expense_budgets[k] = st.number_input(
                    f"{k} 예산 (원)", value=st.session_state.expense_budgets[k], step=10000, key=f"exp_{k}"
                )

    # 2. 거래 등록 폼
    st.subheader("✍️ 내역 입력")
    with st.form("entry_form", clear_on_submit=True):
        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            trans_type = st.radio("구분", ["지출", "수입", "저축·투자"], horizontal=True)
            trans_date = st.date_input("날짜", datetime.date.today())
        
        tree = CATEGORY_TREE[trans_type]
        main_cats = list(tree.keys())
        
        with f_col2:
            main_cat = st.selectbox("대분류", main_cats)
            sub_cat = st.selectbox("소분류", tree[main_cat])
            
        with f_col3:
            amount = st.number_input("금액 (원)", min_value=0, step=1000, value=0)
            memo = st.text_input("메모 (선택사항)")

        submit = st.form_submit_button("내역 등록하기", use_container_width=True)

        if submit and amount > 0:
            new_tx = {
                "id": str(datetime.datetime.now().timestamp()),
                "date": str(trans_date),
                "type": trans_type,
                "mainCat": main_cat,
                "subCat": sub_cat,
                "amount": int(amount),
                "memo": memo if memo else "-"
            }
            st.session_state.transactions.append(new_tx)
            st.success("✅ 등록되었습니다.")

    # 3. 차트 및 예산 현황
    df = pd.DataFrame(st.session_state.transactions)
    if not df.empty and (df["type"] == "지출").any():
        exp_df = df[df["type"] == "지출"]
        spent_by_cat = exp_df.groupby("mainCat")["amount"].sum().reset_index()

        st.markdown("---")
        st.subheader("🍩 지출 비율 및 예산 현황")
        
        c1, c2 = st.columns([1, 1])
        with c1:
            fig = px.pie(spent_by_cat, values="amount", names="mainCat", hole=0.5, title="카테고리별 지출 비율")
            st.plotly_chart(fig, use_container_width=True)
            
        with c2:
            st.write("📊 **지출 소진 현황**")
            for cat, limit in st.session_state.expense_budgets.items():
                spent = exp_df[exp_df["mainCat"] == cat]["amount"].sum() if cat in exp_df["mainCat"].values else 0
                ratio = (spent / limit) * 100 if limit > 0 else 0
                
                if ratio > 100:
                    st.error(f"🚨 **{cat}**: {spent:,} / {limit:,}원 ({ratio:.1f}% 소진 - 초과)")
                elif ratio >= 80:
                    st.warning(f"⚠️ **{cat}**: {spent:,} / {limit:,}원 ({ratio:.1f}% 소진 - 주의)")
                else:
                    st.info(f"✅ **{cat}**: {spent:,} / {limit:,}원 ({ratio:.1f}% 소진)")

# ==========================================
# [탭 2] 월별 요약
# ==========================================
with tab2:
    st.subheader("📅 월별 수입 / 지출 정산")
    if not df.empty:
        df["month"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m")
        selected_month = st.selectbox("조회할 월 선택", sorted(df["month"].unique(), reverse=True))
        
        m_df = df[df["month"] == selected_month]
        m_inc = m_df[m_df["type"] == "수입"]["amount"].sum()
        m_exp = m_df[m_df["type"] == "지출"]["amount"].sum()
        m_sav = m_df[m_df["type"] == "저축·투자"]["amount"].sum()
        m_net = m_inc - m_exp
        
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("💵 총 수입", f"+{m_inc:,}원")
        col2.metric("💸 총 지출", f"-{m_exp:,}원")
        col3.metric("🌱 저축·투자", f"{m_sav:,}원")
        col4.metric("💰 최종 잔액", f"{m_net:,}원")
    else:
        st.info("등록된 내역이 없습니다.")

# ==========================================
# [탭 3] 내역 조회 및 삭제 관리
# ==========================================
with tab3:
    st.subheader("📝 전체 내역 조회 및 필터")
    if not df.empty:
        f_type = st.selectbox("구분 필터", ["전체", "수입", "지출", "저축·투자"])
        keyword = st.text_input("검색어 (항목 또는 메모)")

        filtered_df = df.copy()
        if f_type != "전체":
            filtered_df = filtered_df[filtered_df["type"] == f_type]
        if keyword:
            filtered_df = filtered_df[
                filtered_df["mainCat"].str.contains(keyword) | 
                filtered_df["subCat"].str.contains(keyword) | 
                filtered_df["memo"].str.contains(keyword)
            ]

        st.write(f"**총 {len(filtered_df)}건** | 합계: **{filtered_df['amount'].sum():,}원**")
        
        # 내역 테이블 뷰
        display_df = filtered_df[["date", "type", "mainCat", "subCat", "amount", "memo"]].rename(
            columns={"date": "날짜", "type": "구분", "mainCat": "대분류", "subCat": "소분류", "amount": "금액", "memo": "메모"}
        )
        st.dataframe(display_df, use_container_width=True)

        # 개별 삭제 기능
        st.markdown("---")
        st.write("🗑️ **내역 삭제**")
        del_target = st.selectbox(
            "삭제할 내역 선택",
            options=filtered_df["id"].tolist(),
            format_func=lambda x: f"[{df.loc[df['id']==x, 'date'].values[0]}] {df.loc[df['id']==x, 'mainCat'].values[0]} - {df.loc[df['id']==x, 'amount'].values[0]:,}원 ({df.loc[df['id']==x, 'memo'].values[0]})"
        )
        if st.button("선택한 내역 삭제", type="primary"):
            st.session_state.transactions = [t for t in st.session_state.transactions if t["id"] != del_target]
            st.success("내역이 삭제되었습니다.")
            st.rerun()
    else:
        st.info("등록된 내역이 없습니다.")