import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio

# --- 1. 기본 및 폰트 설정 ---
st.set_page_config(page_title="영업팀 매출 대시보드", page_icon="📈", layout="wide")

# Plotly 한글 폰트 설정
pio.templates.default = "plotly_white"
pio.templates["plotly_white"].layout.font.family = "Malgun Gothic"

# --- 2. 데이터 로드 ---
@st.cache_data
def load_data():
    # 클라우드 배포(GitHub) 연동을 위해 상대 경로 사용
    file_path = '영업팀_매출데이터.xlsx'
    df = pd.read_excel(file_path)
    
    # 타입 변환 및 전처리
    df['날짜'] = pd.to_datetime(df['날짜'], errors='coerce')
    df['매출'] = pd.to_numeric(df['매출'], errors='coerce').fillna(0)
    df['건수'] = pd.to_numeric(df['건수'], errors='coerce').fillna(0)
    df['목표매출'] = pd.to_numeric(df['목표매출'], errors='coerce').fillna(0)
    
    return df

try:
    df = load_data()
except Exception as e:
    st.error(f"❌ 데이터 파일을 불러오지 못했습니다. 경로를 확인해주세요: {e}")
    st.stop()

# --- 3. 좌측 사이드바 필터 ---
st.sidebar.header("🎛️ 데이터 필터링")

# 날짜가 NaT(결측치)인 경우 필터링 시 에러가 날 수 있으므로 제외한 유효 범위 산출
valid_dates = df['날짜'].dropna()
min_date = valid_dates.min().date()
max_date = valid_dates.max().date()

try:
    start_date, end_date = st.sidebar.date_input(
        "날짜 범위 선택",
        [min_date, max_date],
        min_value=min_date,
        max_value=max_date
    )
except ValueError:
    st.sidebar.error("날짜 범위를 올바르게 선택해주세요.")
    st.stop()

# 단일 선택 드롭다운 (지역), 다중 선택 필터 (카테고리)
regions = ['전체'] + list(df['지역'].dropna().unique())
selected_region = st.sidebar.selectbox("📍 지역 선택", regions)

categories = ['전체'] + list(df['상품카테고리'].dropna().unique())
selected_category = st.sidebar.selectbox("📦 상품 카테고리 선택", categories)

# --- 필터 적용 ---
if selected_region == '전체':
    region_mask = True
else:
    region_mask = (df['지역'] == selected_region)

if selected_category == '전체':
    category_mask = True
else:
    category_mask = (df['상품카테고리'] == selected_category)

mask = (
    (df['날짜'].dt.date >= start_date) & 
    (df['날짜'].dt.date <= end_date) & 
    region_mask & 
    category_mask
)
filtered_df = df.loc[mask]

# --- 4. 메인 화면: KPI 지표 ---
st.title("📈 영업팀 핵심 실적 대시보드")
st.markdown("선택된 기간 및 지역/카테고리의 영업 성과 추이를 확인할 수 있습니다.")
st.markdown("---")

total_sales = filtered_df['매출'].sum()
total_target = filtered_df['목표매출'].sum()
total_orders = filtered_df['건수'].sum()

# 달성률 계산 (ZeroDivisionError 방지)
achievement_rate = (total_sales / total_target * 100) if total_target > 0 else 0.0

# --- 커스텀 CSS로 KPI 카드 스타일링 (글씨 2배 크게, 수치 빨간색) ---
st.markdown("""
<style>
.kpi-title {
    font-size: 2em;
    font-weight: bold;
    color: #333333;
    margin-bottom: 5px;
}
.kpi-value {
    font-size: 3em;
    font-weight: bold;
    color: #ff4b4b; /* 스트림릿 기본 빨간색 계열 */
    margin-bottom: 20px;
}
</style>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown('<div class="kpi-title">총 매출액 (원)</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="kpi-value">{total_sales:,.0f} 원</div>', unsafe_allow_html=True)
with col2:
    st.markdown('<div class="kpi-title">총 목표매출 달성률 (%)</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="kpi-value">{achievement_rate:.1f} %</div>', unsafe_allow_html=True)
with col3:
    st.markdown('<div class="kpi-title">총 거래 건수</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="kpi-value">{total_orders:,.0f} 건</div>', unsafe_allow_html=True)

st.markdown("---")

# --- 5. 분석 차트 (탭 UI) ---
tab1, tab2, tab3 = st.tabs(["📉 매출 추세", "🏆 지역/담당자별 실적", "🍕 상품 카테고리 비중"])

with tab1:
    st.subheader("일별 매출 및 거래 건수 추세")
    if not filtered_df.empty:
        daily_sales = filtered_df.groupby('날짜', as_index=False)[['매출', '건수']].sum()
        
        # 날짜 형식을 '0000년 00월 00일' 한글 형식으로 포맷팅 (차트 표시용)
        daily_sales['날짜_str'] = daily_sales['날짜'].dt.strftime('%Y년 %m월 %d일')
        
        # 선 차트
        fig1 = px.line(daily_sales, x='날짜_str', y='매출', markers=True, title="기간별 총 매출액 변화",
                       labels={'날짜_str': '날짜', '매출': '매출액'})
        fig1.update_yaxes(tickformat=",.0f")
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.warning("조건에 맞는 데이터가 없습니다.")

with tab2:
    st.subheader("매출 상위 지역 및 우수 담당자")
    col2_1, col2_2 = st.columns(2)
    
    with col2_1:
        if not filtered_df.empty:
            region_sales = filtered_df.groupby('지역', as_index=False)['매출'].sum().sort_values('매출', ascending=True)
            fig_region = px.bar(region_sales, x='매출', y='지역', orientation='h', 
                                title="📍 지역별 매출 순위", color='매출', color_continuous_scale="Blues")
            fig_region.update_xaxes(tickformat=",.0f")
            st.plotly_chart(fig_region, use_container_width=True)
            
    with col2_2:
        if not filtered_df.empty:
            rep_sales = filtered_df.groupby('담당자', as_index=False)['매출'].sum().sort_values('매출', ascending=True)
            # 담당자가 너무 많을 경우 상위 10명만
            if len(rep_sales) > 10:
                rep_sales = rep_sales.tail(10)
            fig_rep = px.bar(rep_sales, x='매출', y='담당자', orientation='h', 
                             title="🧑‍💼 담당자별 매출 순위 (TOP 10)", color='매출', color_continuous_scale="Oranges")
            fig_rep.update_xaxes(tickformat=",.0f")
            st.plotly_chart(fig_rep, use_container_width=True)

with tab3:
    st.subheader("어떤 상품이 가장 높은 비중을 차지할까?")
    if not filtered_df.empty:
        cat_sales = filtered_df.groupby('상품카테고리', as_index=False)['매출'].sum()
        fig_cat = px.pie(cat_sales, values='매출', names='상품카테고리', 
                         title="📦 상품 카테고리별 매출 점유율", hole=0.3)
        fig_cat.update_traces(textinfo='percent+label')
        st.plotly_chart(fig_cat, use_container_width=True)
    else:
        st.warning("조건에 맞는 데이터가 없습니다.")

st.markdown("---")

# --- 6. 하단 상세 테이블 ---
st.subheader("📋 상세 분석 데이터 (Raw Data)")
st.caption("아래 표의 컬럼명을 클릭하여 정렬하거나, 우측 상단 다운로드 버튼으로 전체 데이터를 저장할 수 있습니다.")
# 화면에 보기 깔끔하도록 매출, 건수, 목표매출 포맷팅 적용버전 표출
display_df = filtered_df.copy()
# 날짜가 datetime인 경우 strftime 적용
display_df['날짜'] = display_df['날짜'].dt.strftime('%Y-%m-%d')
for col in ['매출', '건수', '목표매출']:
    display_df[col] = display_df[col].apply(lambda x: f"{x:,.0f}")

st.dataframe(display_df.sort_values(by='날짜', ascending=False), use_container_width=True)
