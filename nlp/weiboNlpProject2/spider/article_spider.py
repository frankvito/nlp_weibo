"""
    微博内容爬取，以及存csv文件
    https://weibo.com/ajax/feed/hottimeline?group_id=1028032222&containerid=102803_2222&extparam=discover%7Cnew_feed
"""
import csv
import os
import time
from datetime import datetime

import requests

from util.stringUtil import clean_string


def init_csv():
    """
    初始化操作，判断csv文件是否存在，不存在就创建一个
    :return:
    """
    if not os.path.exists('article_data.csv'):  # 存在则创建一个
        with open('article_data.csv', 'w', encoding='utf8',
                  newline='') as file:  # newline=''参数，参数用于控制换行符的行为 这表示禁用自动换行符转换，即写入文件时使用原始的换行符（例如\r\n或\n）。这对于处理CSV文件时避免不必要的空行特别有用。
            writer = csv.writer(file)
            writer.writerow([
                'id',  # 帖子id
                'text_raw',  # 内容
                'reposts_count',  # 转发总数
                'comments_count',  # 评论总数
                'attitudes_count',  # 点赞总数
                'region_name',  # 发布位置 少部分没有这个值
                'created_at',  # 创建日期
                'articleType',  # 帖子类型
                'articleUrl',  # 帖子地址   https://weibo.com/userid/mblogid
                'authorId',  # 用户id
                'authorName',  # 用户名称
                'authorHomeUrl'  # 用户主页地址
            ])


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


def getAllTypeList():
    """
    获取所有微博类别信息
    :return:
    """
    allTypeList = []
    with open('arctype.csv', 'r', encoding='utf8',
              newline='') as file:  # newline=''参数，参数用于控制换行符的行为 这表示禁用自动换行符转换，即写入文件时使用原始的换行符（例如\r\n或\n）。这对于处理CSV文件时避免不必要的空行特别有用。
        reader = csv.reader(file)
        next(reader)
        for articleType in reader:
            allTypeList.append(articleType)
    return allTypeList


def writeToCsv(row):
    """
    写入csv操作 a 追加 写入
    :param arcType:
    :return:
    """
    with open('article_data.csv', 'a', encoding='utf8',
              newline='') as file:
        writer = csv.writer(file)
        writer.writerow(row)


def parseJson(json, articleType):
    """
    解析Json数据
    :param json:
    :param json:
    :return:
    """
    articleList = json['statuses']
    for article in articleList:
        id = article['id']
        text_raw = clean_string(article['text_raw'])
        reposts_count = article['reposts_count']
        comments_count = article['comments_count']
        attitudes_count = article['reposts_count']
        region_name = article.get('region_name', '发布于').replace('发布于', '').strip()
        created_at = datetime.strptime(article['created_at'], "%a %b %d %H:%M:%S %z %Y").strftime("%Y-%m-%d %H:%M:%S")
        articleUrl = 'https://weibo.com/%s/%s' % (article['user']['id'], article['mblogid'])
        authorId = article['user']['id']
        authorName = article['user']['screen_name']
        authorHomeUrl = 'https://weibo.com/u/%s' % article['user']['id']

        writeToCsv([
            id,
            text_raw,
            reposts_count,
            comments_count,
            attitudes_count,
            region_name,
            created_at,
            articleType,
            articleUrl,
            authorId,
            authorName,
            authorHomeUrl
        ])


def start():
    url = 'https://weibo.com/ajax/feed/hottimeline'
    init_csv()
    allTypeList = getAllTypeList()
    print(allTypeList)
    print("微博内容爬取开始")

    for articleType in allTypeList:
        print('正在爬取类型为：【%s】的微博数据' % articleType[0])
        time.sleep(2)  # 建议改成2秒，稳一点

        # 👇 把原有的 params 替换成下面这个加强版
        params = {
            'group_id': articleType[1],
            'containerid': articleType[2],
            'extparam': 'discover|new_feed',
            'is_refresh': 1,  # 告诉服务器：这是在手动刷新最新内容！
            'since_id': 0,  # 告诉服务器：我要从第0条（也就是最新）开始拿！
            '_t': int(time.time() * 1000)  # 加上当前毫秒级时间戳，保证每次请求都不一样，强制穿透 CDN 缓存！
        }

        jsonHtml = getJsonHtml(url, params)

        # 必须加上这个判断！只有拿到数据才解析
        if jsonHtml is not None:
            parseJson(jsonHtml, articleType[0])
        else:
            print(f"警告：【{articleType[0]}】数据获取失败，已跳过。")
    print("微博内容爬取结束")


if __name__ == '__main__':
    """
    https://weibo.com/ajax/feed/hottimeline?group_id=1028032222&containerid=102803_2222&extparam=discover%7Cnew_feed
    """
    start()
