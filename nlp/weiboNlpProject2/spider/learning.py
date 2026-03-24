import os
import tempfile

# ==========================================
# 🌟 修复 Prophet 中文路径报错的补丁代码
# ==========================================
# 我们在 C 盘根目录建一个纯英文的临时文件夹
custom_temp_dir = r"C:\prophet_temp"
if not os.path.exists(custom_temp_dir):
    os.makedirs(custom_temp_dir)

# 强制让操作系统的临时环境变量和 Python 的 tempfile 指向这个纯英文路径
os.environ['TMPDIR'] = custom_temp_dir
os.environ['TEMP'] = custom_temp_dir
os.environ['TMP'] = custom_temp_dir
tempfile.tempdir = custom_temp_dir


import pandas as pd
from prophet import Prophet
import matplotlib.pyplot as plt


# ==========================================
# 1. 数据前置处理：模拟从数据库获取热词每日出现次数
# ==========================================
def get_hotword_history_from_csv(csv_path, target_word):
    """
    从评论 CSV 中提取目标词每天出现的次数，构造成 Prophet 需要的格式
    """
    print(f"正在读取数据，统计热词: '{target_word}' 的历史热度...")
    try:
        df = pd.read_csv(csv_path, encoding='utf-8')
    except Exception as e:
        print(f"读取 CSV 失败: {e}")
        return pd.DataFrame()

    # 过滤掉没有内容的数据
    df = df.dropna(subset=['text_raw', 'created_at'])

    # 筛选出包含目标词的评论
    df_contains_word = df[df['text_raw'].str.contains(target_word, na=False)].copy()

    if df_contains_word.empty:
        print(f"警告：CSV 中没有找到包含 '{target_word}' 的评论。")
        return pd.DataFrame()

    # 提取日期部分 (去掉时分秒)
    df_contains_word['ds'] = pd.to_datetime(df_contains_word['created_at']).dt.date

    # 按天分组统计出现次数 (生成 y 值)
    history_df = df_contains_word.groupby('ds').size().reset_index(name='y')

    # 转换列类型以匹配 Prophet 需求
    history_df['ds'] = pd.to_datetime(history_df['ds'])
    history_df['y'] = pd.to_numeric(history_df['y'], errors="coerce").fillna(0)
    history_df = history_df.sort_values("ds")

    return history_df


# ==========================================
# 2. 核心机器学习部分：Prophet 时序预测
# ==========================================
def predict_future_hotword_trend(hist_df, days_to_predict=7):
    if hist_df.empty or len(hist_df) < 2:
        print("历史数据不足，无法进行 Prophet 训练和预测（至少需要两天的历史数据）。")
        return None, None

    # 1. 补全缺失的日期（确保时间序列是连续的，中间没有日期的断层补 0）
    full_range = pd.date_range(hist_df["ds"].min(), hist_df["ds"].max(), freq="D")
    full_df = pd.DataFrame({"ds": full_range}).merge(hist_df, on="ds", how="left")
    full_df["y"] = full_df["y"].fillna(0)

    print("\n--- 训练数据准备完毕 ---")
    print(full_df.tail())  # 打印最后几天的训练数据看看

    # 2. 初始化 Prophet 模型
    # 考虑到社交媒体的规律：按周可能有周期性（周末流量和工作日不同），所以开启 weekly_seasonality
    model = Prophet(
        growth="linear",
        yearly_seasonality=False,
        weekly_seasonality=True,
        daily_seasonality=False,
    )

    # 3. 训练模型
    print("\n正在训练 Prophet 模型...")
    model.fit(full_df[["ds", "y"]])

    # 4. 生成未来需要预测的时间轴 (未来7天)
    future = model.make_future_dataframe(periods=days_to_predict, freq="D", include_history=False)

    # 5. 进行预测
    forecast = model.predict(future)

    # 6. 数据后处理 (兜底清洗)
    # Prophet 可能会预测出负数或者小数，但"评论次数"只能是 >= 0 的整数
    forecast['yhat_clean'] = pd.to_numeric(forecast["yhat"], errors="coerce")
    forecast['yhat_clean'] = forecast['yhat_clean'].fillna(0).clip(lower=0).round().astype(int)

    return full_df, forecast


# ==========================================
# 3. 执行入口与可视化展示
# ==========================================
if __name__ == "__main__":
    CSV_FILE_PATH = 'comment_data.csv'  # 你的评论数据文件
    TARGET_HOT_WORD = '支持'  # 你可以修改为你想要预测的词，比如 "支持", "维权", "男", "女" 等

    # 获取历史数据
    history_data = get_hotword_history_from_csv(CSV_FILE_PATH, TARGET_HOT_WORD)

    # 进行预测
    historical_df, forecast_df = predict_future_hotword_trend(history_data, days_to_predict=7)

    if historical_df is not None and forecast_df is not None:
        print(f"\n--- '{TARGET_HOT_WORD}' 未来 7 天热度预测结果 ---")
        for index, row in forecast_df.iterrows():
            date_str = row['ds'].strftime('%Y-%m-%d')
            print(f"日期: {date_str} | 预测出现次数: {row['yhat_clean']}")

        # 画个简单的折线图让你直观感受一下 (模拟前端的 Echarts)
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
        plt.figure(figsize=(10, 5))

        # 画历史数据 (实线)
        plt.plot(historical_df['ds'], historical_df['y'], label='历史实际热度', marker='o')
        # 画预测数据 (虚线)
        plt.plot(forecast_df['ds'], forecast_df['yhat_clean'], label='未来预测热度', linestyle='--', marker='x',
                 color='red')

        plt.title(f"热词 '{TARGET_HOT_WORD}' 趋势预测模型输出结果")
        plt.xlabel("日期")
        plt.ylabel("出现次数")
        plt.legend()
        plt.grid(True)
        plt.show()