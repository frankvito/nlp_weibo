"""
    微博评论内容 爬虫代码 把微博评论信息存到csv文件
    https://weibo.com/ajax/statuses/buildComments?id=5187478260549274&is_show_bulletin=2
"""
import csv
import os
import time
from datetime import datetime

import requests

from util.stringUtil import clean_string


def init_csv():
    """
    初始化操作，判断csv文件是否存在，不能存在就创建一个
    :return:
    """
    if not os.path.exists('comment_data.csv'):  # 不存在就创建一个
        with open('comment_data.csv', 'w', encoding='utf8',
                  newline='') as file:  # newline=''参数，参数用于控制换行符的行为 这表示禁用自动换行符转换，即写入文件时使用原始的换行符（例如\r\n或\n）。这对于处理CSV文件时避免不必要的空行特别有用。
            writer = csv.writer(file)
            writer.writerow([
                'id',  # 评论信息id
                'text_raw',  # 评论内容
                'created_at',  # 创建日期
                'source',  # 发布位置 少部分没有这个值
                'like_counts',  # 点赞数
                'articleId',  # 微博id
                'userId',  # 评论用户id
                'userName',  # 评论用户名称
                'gender',  # 性别
                'userHomeUrl'  # 评论用户主页地址
            ])


def getAllArticleList():
    """
    获取所有微博信息
    :return:
    """
    articleList = []
    with open('article_data.csv', 'r', encoding='utf-8') as file:
        csv_reader = csv.reader(file)
        next(csv_reader)
        for article in csv_reader:
            articleList.append(article)
    return articleList


import time
from requests.exceptions import ChunkedEncodingError, RequestException


def getJsonHtml(url, params, max_retries=3):
    """
    请求获取html内容，自带自动重试和防断流机制
    """
    headers = {
        'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        # 下面是你刚刚抓取的最新的全量 Cookie
        'Cookie': "XSRF-TOKEN=7Go2EbyK_1zAtMA-u75iyIw0; SCF=AgZjCGxPYZ2vMSbRotgHVZBx9nLJm3xtp0GLg-ifS8Udys7AReIzv8SOEUwFjNUARC8RiFjdNed8EgoRCXDlK3I.; _s_tentry=passport.weibo.com; Apache=7189408470464.597.1774252067234; SINAGLOBAL=7189408470464.597.1774252067234; ULV=1774252067236:1:1:1:7189408470464.597.1774252067234:; WBPSESS=QO8YnuAAFZvxdEBejMmQ-lBRgqDZxPVv7LQRZ6_6KiefA9E8fS3LlrHNrNJTLg8kJPSlz0SJ-P2kyhg7OcWXgHsuvep19XA4pzSy0t5MWhCOPMNNxSWawmOPFCg7aHFy7ZTLp7c1Lo0xnL6vK4XUog==; PC_TOKEN=24d8cabba6; ALF=1776845342; SUB=_2A25ExIVODeRhGeVP4lAV-SvOzTiIHXVnu5iGrDV8PUJbkNANLUz6kW1NTPRB9ZkPbFfaBpBTvGirJ9KTvVSDy9B7; SUBP=0033WrSXqPxfM725Ws9jqgMF55529P9D9WFPzCUvKshVYdiRiTyuMV_U5JpX5KzhUgL.Foep1KzX1K-ESoB2dJLoIEnLxK.L1KnLB.qLxKqL122L1KeLxK.L1h5L12qLxKMLB-zLBKHVgKLi",
        'Referer': "https://weibo.com/",
        'Accept': "application/json, text/plain, */*",
        'Connection': 'close',
        # 下面这个是你单独提取出来的 X-Xsrf-Token
        'X-Xsrf-Token': "7Go2EbyK_1zAtMA-u75iyIw0"
    }

    # 加入重试机制，默认最多重试 3 次
    for attempt in range(max_retries):
        try:
            # 加入 timeout 防止程序一直卡死等响应
            response = requests.get(url, headers=headers, params=params, timeout=15)

            if response.status_code == 200:
                return response.json()
            else:
                print(f"请求失败，状态码: {response.status_code}")
                return None

        # 专门捕获传输到一半断开的异常
        except ChunkedEncodingError:
            print(f"⚠️ 传输中断(ChunkedEncodingError)，正在进行第 {attempt + 1} 次重试...")
            time.sleep(2)  # 缓一缓再试

        # 捕获其他网络异常（比如超时、DNS解析失败）
        except RequestException as e:
            print(f"⚠️ 网络请求异常: {e}，正在进行第 {attempt + 1} 次重试...")
            time.sleep(2)

    # 如果重试了 max_retries 次还是不行，就返回 None，让外层的 if 判断跳过这个类别
    print("❌ 重试次数用尽，该类别放弃抓取。")
    return None

def writeToCsv(row):
    """
    写入csv操作 a操作 尾部追加 写入操作
    :param row:
    :return:
    """
    with open('comment_data.csv', 'a', encoding='utf8',
              newline='') as file:
        writer = csv.writer(file)
        writer.writerow(row)


def parseJson(json, articleId):
    """
    解析json数据
    :param json:
    :param articleId:
    :return:
    """
    commentList = json['data']
    for comment in commentList:
        id = comment['id']
        text_raw = clean_string(comment['text_raw'])
        created_at = datetime.strptime(comment['created_at'], "%a %b %d %H:%M:%S %z %Y").strftime("%Y-%m-%d %H:%M:%S")
        source = comment.get('source', '来自').replace('来自', '').strip()
        like_counts = comment['like_counts']
        userId = comment['user']['id']
        userName = comment['user']['screen_name']
        gender = '男'
        g = comment['user']['gender']
        if g == 'f':
            gender = '女'
        userHomeUrl = 'https://weibo.com/u/%s' % comment['user']['id']

        writeToCsv([
            id,  # 评论信息id
            text_raw,
            created_at,
            source,
            like_counts,
            articleId,
            userId,
            userName,
            gender,
            userHomeUrl
        ])


def start():
    url = 'https://weibo.com/ajax/statuses/buildComments'
    init_csv()
    articleList = getAllArticleList()
    print("微博内容评论信息爬取开始")
    for article in articleList:
        print('正在爬取标题为：【%s】的微博评论数据' % article[1])
        time.sleep(2)
        params = {
            'id': article[0],
            'is_show_bulletin': 2
        }
        jsonHtml = getJsonHtml(url, params)
        if jsonHtml:
            parseJson(jsonHtml, article[0])
    print("微博内容评论信息爬取结束")


if __name__ == '__main__':
    start()
