import pandas as pd
from sqlalchemy import create_engine

# 1. 数据库配置（请仔细核对以下信息）
DB_USER = 'root'
# 👇【注意】把下面的 '123456' 替换成你刚刚在 DataGrip 里测试成功的真实 MySQL 密码！
DB_PASSWORD = 'xjtuse'
DB_HOST = 'localhost'
DB_PORT = '3306'
DB_NAME = 'weibo_db'  # 我们刚刚在 DataGrip 创建的数据库名

# 2. 构建连接引擎 (务必保留 ?charset=utf8mb4)
engine_url = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"

try:
    print("正在尝试连接 MySQL 数据库...")
    engine = create_engine(engine_url)
    # 测试连接，如果报错会跳到 except 块
    with engine.connect() as conn:
        print("✅ 数据库连接成功！开始处理数据...\n")
except Exception as e:
    print("❌ 数据库连接失败！请检查密码是否正确。")
    print(f"具体错误: {e}")
    exit()


def save_csv_to_db():
    try:
        # 3. 处理文章数据
        print("正在读取 article_data.csv ...")
        # 如果你的文件不在当前同级目录下，请填入绝对路径，例如 r"C:\Users\张淇\..."
        df_article = pd.read_csv('article_data.csv', encoding='utf-8')

        print("正在写入 t_article 表 ...")
        # if_exists='replace' 意味着如果表已经存在，就清空重写；如果你想追加，用 'append'
        df_article.to_sql('t_article', con=engine, if_exists='replace', index=False)
        print("✅ article_data.csv 成功存入数据库！\n")

        # 4. 处理评论数据
        print("正在读取 comment_data.csv ...")
        df_comment = pd.read_csv('comment_data.csv', encoding='utf-8')

        print("正在写入 t_comment 表 ...")
        df_comment.to_sql('t_comment', con=engine, if_exists='replace', index=False)
        print("✅ comment_data.csv 成功存入数据库！")

    except FileNotFoundError as e:
        print(f"❌ 找不到 CSV 文件，请检查文件路径是否正确: {e}")
    except Exception as e:
        print(f"❌ 数据保存过程中出现异常: {e}")


if __name__ == '__main__':
    save_csv_to_db()