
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


# ========================================
# 2. 動画・アンケート設定
# ========================================

CONDITIONS = {
    "desire": {
        "name": "欲求",
        "filename": "desire"
    },
    "desire_strategy_dialogue": {
        "name": "欲求＋戦略＋対話履歴",
        "filename": "desire_strategy_dialogue"
    },
    "dialogue": {
        "name": "対話履歴",
        "filename": "dialogue"
    }
}


# 条件の略記
D = "desire"
DSD = "desire_strategy_dialogue"
H = "dialogue"


def make_episode(episode, order):
    """
    指定されたエピソードと条件順から動画リストを生成する。
    """

    videos = []

    for condition in order:

        videos.append({
            "id": f"episode{episode}_{condition}",
            "episode": f"エピソード{episode}",
            "episode_number": episode,
            "condition": condition,
            "condition_name": CONDITIONS[condition]["name"],
            "path": (
                f"videos/episode{episode}_"
                f"{CONDITIONS[condition]['filename']}.mp4"
            )
        })

    return videos


# ========================================
# 12種類のアンケート
# ========================================

QUESTIONNAIRES = {

    "1": {
        "name": "アンケート1",
        "episodes": [
            (3, [D, DSD, H]),
            (1, [D, DSD, H])
        ]
    },

    "2": {
        "name": "アンケート2",
        "episodes": [
            (1, [D, DSD, H]),
            (3, [D, DSD, H])
        ]
    },

    "3": {
        "name": "アンケート3",
        "episodes": [
            (3, [DSD, H, D]),
            (2, [DSD, H, D])
        ]
    },

    "4": {
        "name": "アンケート4",
        "episodes": [
            (2, [DSD, H, D]),
            (3, [DSD, H, D])
        ]
    },

    "5": {
        "name": "アンケート5",
        "episodes": [
            (3, [H, D, DSD]),
            (5, [H, D, DSD])
        ]
    },

    "6": {
        "name": "アンケート6",
        "episodes": [
            (5, [H, D, DSD]),
            (3, [H, D, DSD])
        ]
    },

    "7": {
        "name": "アンケート7",
        "episodes": [
            (4, [D, DSD, H]),
            (1, [H, DSD, D])
        ]
    },

    "8": {
        "name": "アンケート8",
        "episodes": [
            (1, [H, DSD, D]),
            (4, [D, DSD, H])
        ]
    },

    "9": {
        "name": "アンケート9",
        "episodes": [
            (4, [DSD, H, D]),
            (2, [D, H, DSD])
        ]
    },

    "10": {
        "name": "アンケート10",
        "episodes": [
            (2, [D, H, DSD]),
            (4, [DSD, H, D])
        ]
    },

    "11": {
        "name": "アンケート11",
        "episodes": [
            (4, [H, D, DSD]),
            (5, [DSD, D, H])
        ]
    },

    "12": {
        "name": "アンケート12",
        "episodes": [
            (5, [DSD, D, H]),
            (4, [H, D, DSD])
        ]
    }
}


# 各アンケートの動画リストを生成
for questionnaire in QUESTIONNAIRES.values():

    questionnaire["videos"] = [
        video
        for episode, order in questionnaire["episodes"]
        for video in make_episode(episode, order)
    ]


# ========================================
# 3. 評価項目
# ========================================

BASE_QUESTIONS = [
    "女性ロボットの内面にある感情や考えを、どの程度感じ取ることができましたか。",
    "女性ロボットの動きによって、発話だけでは伝わらない情報がどの程度補われていると感じましたか。",
    "女性ロボットが独自の人格を持って話しているように、どの程度感じましたか。",
    "対話中の女性ロボットの動きを、どの程度自然だと感じましたか。",
    "女性ロボットが対話にどの程度のめり込んでいると感じましたか。"
]


# ========================================
# 4. Google Sheets接続
# ========================================

@st.cache_resource
def get_worksheet():

    credentials = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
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
        value_input_option="USER_ENTERED" # type: ignore
    )


# ========================================
# 5. セッション管理
# ========================================

def initialize_session():

    defaults = {

        # ページ管理
        "page": "input",

        # 参加者情報
        "worker_name": "",

        # 割り当てアンケート
        "condition": None,

        # 現在の動画番号
        "video_index": 0,

        # 現在のフェーズ
        "phase": "watch",

        # 時間計測
        "page_started_at": None,
        "page_started_monotonic": None,
        "answer_started_monotonic": None,

        # 回答データ
        "all_answers": [],

        # 視聴時間・回答時間
        "all_view_times": [],
        "all_answer_times": [],

        # 日時
        "all_started_at": [],
        "all_submitted_at": [],

        # 保存状態
        "result_saved": False
    }

    for key, value in defaults.items():

        if key not in st.session_state:

            st.session_state[key] = value


initialize_session()


# ========================================
# 6. 動画ページ開始
# ========================================

def start_video_page():

    st.session_state.phase = "watch"

    st.session_state.page_started_at = (
        datetime.now().astimezone().isoformat(
            timespec="seconds"
        )
    )

    st.session_state.page_started_monotonic = (
        time.monotonic()
    )

    st.session_state.answer_started_monotonic = None


# ========================================
# 7. 入力ページ
# ========================================

def show_input_page():

    st.title("動画評価アンケート")

    st.write(
        """
        これから、2体のロボットが対話する6つの動画を
        視聴していただきます。

        各動画を最後まで視聴した後、
        その動画についてのアンケートに回答していただきます。
        """
    )

    # ------------------------------------
    # ロボット画像
    # ------------------------------------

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

    # ------------------------------------
    # 説明
    # ------------------------------------

    st.info(
        """
        今回のアンケートでは、右側の写真に写っている
        女性型ロボットの動作を評価していただきます。

        今回のアンケートでは、2つのエピソードについて
        それぞれ3つの条件の動画を視聴していただきます。

        各動画の視聴後に、5つの質問に回答してください。

        女性型ロボットの発話内容や表情、身体の動き、
        対話への関わり方などに注目して動画を視聴してください。

        ※動画は飛ばしたり速度を上げたりせずに視聴してください。**不適切な操作が行われた場合には謝礼を支払われません。**
        """
    )

    st.write(
        """
        すべての動画を視聴し、
        それぞれの動画について回答してください。
        """
    )

    # ------------------------------------
    # 参加者情報
    # ------------------------------------

    worker_name = st.text_input(
        "クラウドワークスの表示名",
        placeholder="例：sample_user123"
    )

    # ------------------------------------
    # 開始ボタン
    # ------------------------------------

    if st.button(
        "評価を開始する",
        type="primary"
    ):

        if not worker_name.strip():

            st.error("表示名を入力してください。")

            return

        st.session_state.worker_name = (
            worker_name.strip()
        )

        # アンケートをランダムに割り当て
        st.session_state.condition = random.choice(
            list(QUESTIONNAIRES.keys())
        )

        # 動画番号を初期化
        st.session_state.video_index = 0

        # 回答データを初期化
        st.session_state.all_answers = []

        st.session_state.all_view_times = []

        st.session_state.all_answer_times = []

        st.session_state.all_started_at = []

        st.session_state.all_submitted_at = []

        st.session_state.result_saved = False

        # 最初の動画ページ開始
        start_video_page()

        st.session_state.page = "evaluation"

        st.rerun()


# ========================================
# 8. Google Sheets保存データ作成
# ========================================

def create_result():

    condition = st.session_state.condition

    questionnaire = QUESTIONNAIRES[condition]

    videos = questionnaire["videos"]

    result = [

        # 参加者情報
        st.session_state.worker_name,

        # アンケート識別情報
        condition,

        questionnaire["name"]
    ]

    # ------------------------------------
    # 6本の動画のデータ
    # ------------------------------------

    for i, video in enumerate(videos):

        # エピソード・条件・動画ID
        result.extend([
            video["episode"],
            video["condition_name"],
            video["id"]
        ])

        # 5項目の回答
        result.extend(
            st.session_state.all_answers[i]
        )

        # 初回視聴時間
        result.append(
            st.session_state.all_view_times[i]
        )

        # 回答時間
        result.append(
            st.session_state.all_answer_times[i]
        )

        # 動画ページ開始日時
        result.append(
            st.session_state.all_started_at[i]
        )

        # 回答完了日時
        result.append(
            st.session_state.all_submitted_at[i]
        )

    return result


# ========================================
# 9. 動画評価ページ
# ========================================

def show_evaluation_page():

    index = st.session_state.video_index

    condition = st.session_state.condition

    questionnaire = QUESTIONNAIRES[condition]

    videos = questionnaire["videos"]

    video = videos[index]

    total_videos = len(videos)

    # ------------------------------------
    # ページタイトル
    # ------------------------------------

    st.title("動画評価")

    st.progress(
        (index + 1) / total_videos
    )

    st.caption(
        f"{video['episode']} / "
        f"{video['condition_name']} "
        f"（動画 {index + 1} / {total_videos}）"
    )

    st.divider()

    # ====================================
    # 動画視聴フェーズ
    # ====================================

    if st.session_state.phase == "watch":

        st.write(
            """
            動画を最後まで視聴してください。

            ※動画は飛ばしたり速度を上げたりせずに視聴してください。
            視聴時間は記録されています。**不適切な操作が行われた場合には謝礼を支払われません。**
            """
        )

        st.video(video["path"])

        # --------------------------------
        # 視聴完了ボタン
        # --------------------------------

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

    # ====================================
    # アンケート回答フェーズ
    # ====================================

    st.write(
        """
        動画の内容を振り返りながら、
        以下の質問に回答してください。
        """
    )

    # ------------------------------------
    # 見返し用動画
    # ------------------------------------

    st.subheader("動画（見返し用）")

    st.caption(
        "必要に応じて動画を見返しながら回答してください。"
    )

    st.video(video["path"])

    st.divider()

    # ------------------------------------
    # アンケート
    # ------------------------------------

    st.subheader("アンケート")

    st.caption(
        "1：全くそう思わない ～ 7：非常にそう思う"
    )

    answers = []

    for q_index, question in enumerate(BASE_QUESTIONS):

        st.markdown(
            f"### 質問 {q_index + 1} / {len(BASE_QUESTIONS)}"
        )

        st.write(question)

        answer = st.radio(
            "評価を選択してください",
            options=[1, 2, 3, 4, 5, 6, 7],
            index=None,
            horizontal=True,
            key=f"answer_{condition}_{index}_{q_index}",
            label_visibility="collapsed"
        )

        answers.append(answer)

        st.divider()

    # ====================================
    # 次へボタン
    # ====================================

    button_label = (
        "評価を完了する"
        if index == total_videos - 1
        else "次の動画へ"
    )

    if st.button(
        button_label,
        type="primary"
    ):

        # --------------------------------
        # 未回答チェック
        # --------------------------------

        if any(answer is None for answer in answers):

            st.warning(
                "すべての質問に回答してください。"
            )

            return

        # --------------------------------
        # 回答時間
        # --------------------------------

        answer_elapsed = (
            time.monotonic()
            - st.session_state.answer_started_monotonic
        )

        submitted_at = (
            datetime.now().astimezone().isoformat(
                timespec="seconds"
            )
        )

        # --------------------------------
        # 今回の動画の回答を蓄積
        # --------------------------------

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

        # =================================
        # 次の動画へ
        # =================================

        if index + 1 < total_videos:

            st.session_state.video_index += 1

            start_video_page()

            st.rerun()

        # =================================
        # 全動画終了
        # =================================

        else:

            try:

                result = create_result()

                save_result(result)

                st.session_state.result_saved = True

            except Exception as e:

                # --------------------------------
                # 保存失敗時のデータを取り消す
                # --------------------------------

                st.session_state.all_answers.pop()

                st.session_state.all_answer_times.pop()

                st.session_state.all_started_at.pop()

                st.session_state.all_submitted_at.pop()

                st.error(
                    f"データの保存に失敗しました: {e}"
                )

                st.info(
                    "回答内容は保持されています。"
                    "もう一度「評価を完了する」を押してください。"
                )

                return

            st.session_state.page = "complete"

            st.rerun()


# ========================================
# 10. 完了ページ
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
        以下のひらがな2文字の合言葉を入力してください。

        **「ぽう」**
        """
    )


# ========================================
# 11. ページ切り替え
# ========================================

if st.session_state.page == "input":

    show_input_page()

elif st.session_state.page == "evaluation":

    show_evaluation_page()

elif st.session_state.page == "complete":

    show_complete_page()
