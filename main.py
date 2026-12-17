import streamlit as st
import gspread
import random
import time

from datetime import datetime
from google.oauth2.service_account import Credentials


# ========================================
# 1. 基本設定
# ========================================

st.set_page_config(
    page_title="動画評価アンケート",
    page_icon="📝",
    layout="centered"
)


# ----------------------------------------
# 動画設定
# ----------------------------------------

VIDEOS = {
    "A": [
        {"id": "episode_2", "path": "videos/first/episode_2.mp4"},
        {"id": "episode_4", "path": "videos/first/episode_4.mp4"},
        {"id": "episode_1", "path": "videos/first/episode_1.mp4"},
    ],
    "B": [
        {"id": "episode_5", "path": "videos/second/episode_5.mp4"},
        {"id": "episode_1", "path": "videos/second/episode_1.mp4"},
        {"id": "episode_3", "path": "videos/second/episode_3.mp4"},
    ],
    "C": [
        {"id": "episode_4", "path": "videos/third/episode_4.mp4"},
        {"id": "episode_1", "path": "videos/third/episode_1.mp4"},
        {"id": "episode_2", "path": "videos/third/episode_2.mp4"},
    ]
}


# ----------------------------------------
# アンケート設定
# ----------------------------------------

BASE_QUESTIONS = [
    "女性ロボットの内面をどの程度感じ取ることができましたか。",
    "言葉として明示されていない女性ロボットの意図を、どの程度感じ取ることができましたか。",
    "女性ロボットが独自の人格を持って話しているように、どの程度感じましたか。",
    "対話中の女性ロボットの動きを、どの程度自然だと感じましたか。",
    "女性ロボットが対話にどの程度のめり込んでいると感じましたか。",
]


# 3つの映像の評価順序
VIDEO_POSITIONS = [
    "上の映像",
    "左下の映像",
    "右下の映像",
]


# 質問ごとに3つの映像を評価する
# 質問1：上 → 左下 → 右下
# 質問2：上 → 左下 → 右下
# ...
# 質問5：上 → 左下 → 右下

QUESTIONS = [
    {
        "question": question,
        "position": position,
    }
    for question in BASE_QUESTIONS
    for position in VIDEO_POSITIONS
]


QUESTIONNAIRES = {
    "A": {"name": "アンケート1"},
    "B": {"name": "アンケート2"},
    "C": {"name": "アンケート3"},
}


# ========================================
# 2. Google Sheets接続
# ========================================

@st.cache_resource
def get_worksheet():

    credentials = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
    )

    client = gspread.authorize(credentials)

    spreadsheet = client.open_by_key(
        st.secrets["google_sheet"]["spreadsheet_id"]
    )

    return spreadsheet.worksheet(
        st.secrets["google_sheet"]["worksheet_name"]
    )


def save_result(result):

    worksheet = get_worksheet()

    worksheet.append_row(
        result,
        value_input_option="USER_ENTERED"  # type: ignore
    )


# ========================================
# 3. セッション管理
# ========================================

def initialize_session():

    defaults = {
        "page": "input",
        "worker_name": "",
        "condition": None,
        "video_index": 0,

        # 現在のフェーズ
        "phase": "watch",

        # 時間計測
        "page_started_at": None,
        "page_started_monotonic": None,
        "answer_started_monotonic": None,

        # 動画ごとの回答（各15項目）
        "all_answers": [],

        # 動画ごとの視聴時間・回答時間
        "all_view_times": [],
        "all_answer_times": [],

        # 日時
        "all_started_at": [],
        "all_submitted_at": [],
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


# ----------------------------------------
# 動画ページ開始
# ----------------------------------------

def start_video_page():

    st.session_state.phase = "watch"

    st.session_state.page_started_at = (
        datetime.now().astimezone().isoformat(
            timespec="seconds"
        )
    )

    st.session_state.page_started_monotonic = time.monotonic()

    st.session_state.answer_started_monotonic = None


initialize_session()


# ========================================
# 4. 入力ページ
# ========================================

def show_input_page():

    st.title("動画評価アンケート")

    st.write(
        """
        これから、2体のロボットが対話する3つの動画を
        視聴していただきます。
        """
    )

    col1, col2 = st.columns(2)

    with col1:

        st.image(
            "images/child_robot.jpg",
            width="stretch"
        )

        st.markdown("**子供型ロボット**")

    with col2:

        st.image(
            "images/female_robot.jpg",
            width="stretch"
        )

        st.markdown("**女性型ロボット（評価対象）**")

    st.info(
        """
        今回のアンケートでは、右側の写真に写っている
        女性型ロボットの動作を評価していただきます。

        各動画には、3つの映像が正三角形の頂点に沿って配置されています。

        アンケートでは、各質問について、
        **上 → 左下 → 右下** の順番で、
        それぞれの映像を評価していただきます。

        女性型ロボットの発話内容や表情、身体の動き、
        対話への関わり方などに注目して動画を視聴してください。
        """
    )

    st.write(
        """
        すべての動画を最後まで視聴し、
        それぞれの動画について回答してください。
        """
    )

    worker_name = st.text_input(
        "クラウドワークスの表示名(クラウドワークス名を入力したら、エンターキーを押すのを忘れないでください)",
        placeholder="例：sample_user123"
    )

    if st.button("評価を開始する", type="primary"):

        if not worker_name.strip():

            st.error("表示名を入力してください。")
            return

        st.session_state.worker_name = worker_name.strip()

        # アンケート条件をランダムに決定
        st.session_state.condition = random.choice(
            list(QUESTIONNAIRES.keys())
        )

        st.session_state.video_index = 0

        # 回答データを初期化
        st.session_state.all_answers = []

        st.session_state.all_view_times = []
        st.session_state.all_answer_times = []

        st.session_state.all_started_at = []
        st.session_state.all_submitted_at = []

        # 最初の動画ページの計測開始
        start_video_page()

        st.session_state.page = "evaluation"

        st.rerun()


# ========================================
# 5. 動画評価ページ
# ========================================

def show_evaluation_page():

    index = st.session_state.video_index

    condition = st.session_state.condition

    videos = VIDEOS[condition]

    video = videos[index]

    questionnaire = QUESTIONNAIRES[condition]

    # 1動画につき15項目
    total_questions = len(QUESTIONS)

    st.title("動画評価")

    st.progress(
        (index + 1) / len(videos)
    )

    st.caption(
        f"動画 {index + 1} / {len(videos)}"
    )

    st.divider()

    # ========================================
    # 動画視聴フェーズ
    # ========================================

    if st.session_state.phase == "watch":

        st.write(
            """
            動画を最後まで視聴してください。

            ※動画は飛ばしたり速度を上げたりせずに視聴してください。
            視聴時間は記録されており、不適切な操作が確認された場合は
            謝礼をお支払いできません。
            """
        )

        st.video(video["path"])

        if st.button(
            "視聴完了・回答へ",
            type="primary"
        ):

            # 動画視聴時間
            elapsed = (
                time.monotonic()
                - st.session_state.page_started_monotonic
            )

            st.session_state.all_view_times.append(
                round(elapsed, 2)
            )

            # 回答時間の計測開始
            st.session_state.answer_started_monotonic = (
                time.monotonic()
            )

            st.session_state.phase = "answer"

            st.rerun()

        return

    # ========================================
    # アンケート回答フェーズ
    # ========================================

    st.write(
        """
        動画の内容を振り返りながら、
        以下の質問に回答してください。

        各質問について、3つの映像を順番に評価してください。
        """
    )

    # ----------------------------------------
    # 見返し用動画
    # ----------------------------------------

    st.subheader("動画（見返し用）")

    st.caption(
        "必要に応じて動画を見返しながら回答してください。"
    )

    st.video(video["path"])

    st.divider()

    # ----------------------------------------
    # アンケート
    # ----------------------------------------

    st.subheader("アンケート")

    st.caption(
        "1：全くそう思わない ～ 7：非常にそう思う"
    )

    answers = []

    # ----------------------------------------
    # 5種類の質問
    # 各質問について、上 → 左下 → 右下
    # ----------------------------------------

    for q_index, question in enumerate(BASE_QUESTIONS):

        st.markdown(
            f"### 質問 {q_index + 1} / {len(BASE_QUESTIONS)}"
        )

        st.write(question)

        # 3つの映像を順番に評価
        for position_index, position in enumerate(VIDEO_POSITIONS):

            st.markdown(
                f"**評価対象：{position}**"
            )

            answer = st.radio(
                "評価を選択してください",
                options=[1, 2, 3, 4, 5, 6, 7],
                index=None,
                horizontal=True,
                key=f"answer_{index}_{q_index}_{position_index}",
                label_visibility="collapsed"
            )

            answers.append(answer)

        st.divider()

    # ----------------------------------------
    # 次へボタン
    # ----------------------------------------

    button_label = (
        "評価を完了する"
        if index == len(videos) - 1
        else "次の動画へ"
    )

    if st.button(button_label, type="primary"):

        # 未回答チェック
        if any(answer is None for answer in answers):

            st.warning(
                "すべての質問に回答してください。"
            )

            return

        # ------------------------------------
        # 回答時間
        # ------------------------------------

        answer_elapsed = (
            time.monotonic()
            - st.session_state.answer_started_monotonic
        )

        submitted_at = (
            datetime.now().astimezone().isoformat(
                timespec="seconds"
            )
        )

        # ------------------------------------
        # 今回の動画の回答を蓄積
        # ------------------------------------

        st.session_state.all_answers.append(answers)

        st.session_state.all_answer_times.append(
            round(answer_elapsed, 2)
        )

        st.session_state.all_started_at.append(
            st.session_state.page_started_at
        )

        st.session_state.all_submitted_at.append(
            submitted_at
        )

        # ========================================
        # 次の動画へ
        # ========================================

        if index + 1 < len(videos):

            st.session_state.video_index += 1

            start_video_page()

            st.rerun()

        # ========================================
        # 全動画終了
        # ========================================

        else:

            result = [
                st.session_state.worker_name,
                condition,
            ]

            # ------------------------------------
            # 各動画の回答・時間・日時
            # ------------------------------------

            for i in range(len(videos)):

                # 15項目の回答
                result.extend(
                    st.session_state.all_answers[i]
                )

                # 初回視聴時間
                result.append(
                    st.session_state.all_view_times[i]
                )

                # アンケート回答時間
                result.append(
                    st.session_state.all_answer_times[i]
                )

                # 動画ページ開始日時
                result.append(
                    st.session_state.all_started_at[i]
                )

                # アンケート回答完了日時
                result.append(
                    st.session_state.all_submitted_at[i]
                )

            try:

                save_result(result)

            except Exception as e:

                # 保存失敗時、最後の動画のデータを取り消す
                st.session_state.all_answers.pop()
                st.session_state.all_answer_times.pop()
                st.session_state.all_started_at.pop()
                st.session_state.all_submitted_at.pop()

                st.error(
                    f"データの保存に失敗しました: {e}"
                )

                return

            st.session_state.page = "complete"

            st.rerun()


# ========================================
# 6. 完了ページ
# ========================================

def show_complete_page():

    st.title("評価完了")

    st.success(
        "ご回答は正常に記録されました。"
    )

    st.write(
        """
        ご協力ありがとうございました。
        本実験に参加いただき、誠にありがとうございます。

        終了後は、謝礼入金のため、
        以下のひらがな2文字の合言葉を入れてください。

        「ぽう」
        """
    )


# ========================================
# 7. ページ切り替え
# ========================================

if st.session_state.page == "input":

    show_input_page()

elif st.session_state.page == "evaluation":

    show_evaluation_page()

elif st.session_state.page == "complete":

    show_complete_page()
