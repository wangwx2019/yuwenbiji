import streamlit as st
import requests
from bs4 import BeautifulSoup
from zhipuai import ZhipuAIClient  # 修正：zai → zhipuai

# 页面配置
st.set_page_config(
    page_title="语文笔记生成器",
    page_icon="📚",
    layout="centered"
)

st.title("📚 AI语文笔记生成器")
st.markdown("输入课文名称，AI自动帮你整理结构化学习笔记")

# 你的API Key（已填好，直接用）
API_KEY = "0e600f71a240479b98cceeaab53595d7.airhH6T28UeEwnyq"
client = ZhipuAIClient(api_key=API_KEY)

# 缓存数据，避免重复爬取
@st.cache_data(ttl=3600)
def crawl_lesson_data(lesson_name):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        # 第一步：百度搜索课文（优化：空格→+，搜索更精准）
        search_url = f"https://www.baidu.com/s?wd={lesson_name}+语文课文"
        resp = requests.get(search_url, headers=headers, timeout=10)
        resp.encoding = 'utf-8'
        soup = BeautifulSoup(resp.text, 'lxml')

        # 找到百度百科链接
        baike_link = None
        for a in soup.find_all('a', href=True):
            if 'baike.baidu.com' in a['href']:
                baike_link = a['href']
                baike_link = requests.utils.unquote(baike_link)  # 新增：解码URL
                break
        if not baike_link:
            return None, "未找到该课文的相关资料，请检查课文名称是否正确"

        # 第二步：爬取百度百科内容
        resp = requests.get(baike_link, headers=headers, timeout=10)
        resp.encoding = 'utf-8'
        soup = BeautifulSoup(resp.text, 'lxml')

        # 提取正文内容
        content = []
        for p in soup.find_all('div', class_='lemma-summary'):
            content.append(p.get_text(strip=True))
        for p in soup.find_all('div', class_='para'):
            content.append(p.get_text(strip=True))
        
        full_text = "\n".join(content)
        if len(full_text) < 50:
            return None, "课文内容过短，无法生成有效笔记"
        
        return full_text, None

    except Exception as e:
        return None, f"爬取数据出错：{str(e)}"

# AI整理笔记
def generate_notes(lesson_name, raw_text):
    prompt = f"""
    请你作为资深小学语文老师，根据以下关于《{lesson_name}》的课文资料，生成一份结构化的学习笔记，格式严格按照Markdown，包含以下模块：
    1. 【课文原文】（如果资料中有完整原文则提取，没有则说明）
    2. 【作者简介】
    3. 【课文主题与中心思想】
    4. 【重点字词解析】（含拼音、释义、造句）
    5. 【句子赏析】（3-5句重点句子，分析修辞手法、表达效果）
    6. 【段落结构梳理】
    7. 【课后习题参考答案】（如果资料中有则整理，没有则说明）
    8. 【拓展延伸】（相关背景知识、同类文章推荐）

    要求：语言通俗易懂，适合小学生学习，结构清晰，重点突出，不要冗余内容。
    资料内容：
    {raw_text}
    """
    try:
        response = client.chat.completions.create(
            model="glm-4",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content, None
    except Exception as e:
        return None, f"AI生成笔记出错：{str(e)}"

# 主界面交互
lesson_name = st.text_input("请输入课文名称（如：《富饶的西沙群岛》）", placeholder="例如：《富饶的西沙群岛》《爬山虎的脚》")

if st.button("生成笔记", type="primary", use_container_width=True):
    if not lesson_name:
        st.warning("请先输入课文名称！")
        st.stop()
    
    with st.spinner("正在爬取课文资料..."):
        raw_text, err = crawl_lesson_data(lesson_name)
        if err:
            st.error(err)
            st.stop()
    
    with st.spinner("AI正在整理结构化笔记..."):
        notes, err = generate_notes(lesson_name, raw_text)
        if err:
            st.error(err)
            st.stop()
    
    st.success("笔记生成完成！👇")
    st.markdown("---")
    st.markdown(notes)
    
    # 一键复制功能
    st.markdown("---")
    st.code(notes, language="markdown")
    st.info("👆 上面是可复制的Markdown源码，直接复制到笔记软件/Word即可使用")

# 侧边栏说明
with st.sidebar:
    st.header("使用说明")
    st.markdown("""
    1. 输入完整课文名称（建议带书名号）
    2. 点击「生成笔记」，等待10-30秒
    3. 生成后可直接复制Markdown源码使用
    4. 支持小学1-6年级人教版语文课文
    """)
    st.header("注意事项")
    st.markdown("""
    - 请确保课文名称准确，否则可能找不到资料
    - 部分冷门课文可能资料不全，生成内容会受影响
    - API Key请勿泄露，避免他人盗用
    """)
