import streamlit as st
import os
from openai import OpenAI
import datetime
import json
from pyexpat.errors import messages

print("---------重新执行，渲染展示")

st.set_page_config(
    page_title="AI Partner",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
    }
)
#加载会话列表
def load_sessions():
    session_list = []
    #加载sessions下的 文件
    if os.path.exists("sessions"):
        file_list = os.listdir("sessions")
        for filename in file_list:
            if filename.endswith(".json"):
                session_list.append(filename[:-5])
    session_list.sort(reverse=True)
    return session_list

#加载指定会话
def load_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st.session_state.messages = session_data["messages"]
                st.session_state.nick_name = session_data["nick_name"]
                st.session_state.nature = session_data["nature"]
                st.session_state.current_session = session_name
    except Exception:
        st.error("加载会话失败")


#生成会话标识\
def generate_session_name():
    return datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S")
#保存会话信息的函数
def save_session():
    if st.session_state.current_session:
        session_date = {
            "nick_name": st.session_state.nick_name,
            "nature": st.session_state.nature,
            "current_session": st.session_state.current_session,
            "messages": st.session_state.messages
        }

        # 如果session目录不存在 则创建
        if not os.path.exists("sessions"):
            os.mkdir("sessions")

        # 保存会话信息
        with open(f"sessions/{st.session_state.current_session}.json", "w", encoding="utf-8") as f:
            json.dump(session_date, f, ensure_ascii=False, indent=2)

def delete_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
             os.remove(f"sessions/{session_name}.json")
             if session_name == st.session_state.current_session:
                 st.session_state.messages = []
                 st.session_state.current_session = generate_session_name()
    except Exception:
        st.error("删除会话失败")

#大标题

st.title('AI Partner')
#初始化 聊天信息
if "messages" not in st.session_state:
    st.session_state.messages = []

if "nick_name" not in st.session_state:
    st.session_state.nick_name = "小爱"

if "nature" not in st.session_state:
    st.session_state.nature =  "你是一个助手"

if "current_session" not in st.session_state:
    st.session_state.current_session = generate_session_name()


#侧边栏
with st.sidebar:
    st.subheader("ai控制面板")
    if st.button("新建会话",width = "stretch",icon = "✏️"):
        # 保存当前会话信息
        save_session()

    #创建新的会话
        if st.session_state.messages:
            st.session_state.messages = []
            st.session_state.current_session = generate_session_name()
            save_session()
            st.rerun()
    #会话历史
    st.text("历史会话")
    session_list = load_sessions()
    for session in session_list:
        col1,col2 = st.columns([4,1])
        with col1:
            #三元运算符  如果条件为真 则返回第一个参数 否则返回第二个参数
            if st.button(session,icon = "👉",key = f"load_{session}",type = "primary" if session == st.session_state.current_session else "secondary"):
                load_session(session)
                st.rerun()

        with col2:
            if st.button("",icon = "🗑️",key = f"delete_{session}"):
                delete_session(session)
                st.rerun()

    st.divider()



    st.subheader("伴侣信息")
    nick_name = st.text_input("昵称",placeholder="请输入昵称",value=st.session_state.nick_name)
    if nick_name:
        st.session_state.nick_name = nick_name
    #性格输入框
    nature = st.text_area("性格",placeholder="请输入性格",value=st.session_state.nature)
    if nature:
        st.session_state.nature = nature


#系统提示词
system_prompt = ("""
                你是 %s，现在是用户的伴侣，请完全带入角色
                1，每次只回复一条消息
                2，匹配用户的语言
                3，回复简短，像微信聊天一样
                4，可以用emoji等表情
                5，回复的内容要充分体现性格特征
                伴侣性格：%s
                -
                你必须严格遵守上述规则
""")

#展示聊天信息
st.text(f"会话名称:{st.session_state.current_session}")
for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])
client = OpenAI(
    api_key=os.environ.get('DEEPSEEK_API_KEY'),
    base_url="https://api.deepseek.com")

#消息框
prompt = st.chat_input("请输入你的问题")
if prompt:
    st.chat_message("user").write(prompt)
    print("------------>调用ai大模型提示词",prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content":system_prompt % (st.session_state.nick_name,st.session_state.nature)},
            *st.session_state.messages
        ],
        stream=True
    )

    #非流式
    #print("<----------响应结果",response.choices[0].message.content)
    #st.chat_message("assistant").write(response.choices[0].message.content)

    #流式
    response_message = st.empty()  # 创建一个空的消息框
    full_response = ""
    for chunk in response:
        if chunk.choices[0].delta.content is not None:
            content = chunk.choices[0].delta.content
            full_response += content
            response_message.chat_message("assistant").write(full_response)
    st.session_state.messages.append({"role": "assistant", "content": full_response})

    save_session()