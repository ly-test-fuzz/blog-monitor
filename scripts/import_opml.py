#!/usr/bin/env python3
"""OPML 导入工具 - 从 OPML 文件导入 RSS 源到 config.yaml"""
import argparse
import xml.etree.ElementTree as ET
import yaml
import sys
import os
from typing import List, Dict


def parse_opml(opml_path: str) -> List[Dict]:
    """解析 OPML 文件，提取 RSS 源信息

    Args:
        opml_path: OPML 文件路径

    Returns:
        RSS 源列表，每个源包含 name, url, type 字段
    """
    tree = ET.parse(opml_path)
    root = tree.getroot()

    rss_sources = []

    # OPML 结构: <opml><body><outline .../></body></opml>
    body = root.find('body')
    if body is None:
        print(f"警告: OPML 文件缺少 body 元素")
        return rss_sources

    for outline in body.findall('outline'):
        # 只处理 RSS 类型（xmlUrl 存在表示是 RSS 源）
        xml_url = outline.get('xmlUrl')
        if not xml_url:
            continue

        title = outline.get('title') or outline.get('text') or 'Unknown'
        rss_sources.append({
            'name': title,
            'url': xml_url,
            'type': 'rss',
            'enabled': True
        })

    return rss_sources


def load_config(config_path: str) -> Dict:
    """加载现有配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    if not os.path.exists(config_path):
        print(f"配置文件不存在: {config_path}")
        return {}

    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def merge_rss_sources(config: Dict, rss_sources: List[Dict], replace: bool = False) -> Dict:
    """合并 RSS 源到配置

    Args:
        config: 现有配置
        rss_sources: 新 RSS 源列表
        replace: 是否替换现有的 RSS 源

    Returns:
        合并后的配置
    """
    existing_blogs = config.get('blogs', [])

    if replace:
        # 替换模式：移除所有现有 RSS 源，只保留非 RSS 源
        non_rss_blogs = [b for b in existing_blogs if b.get('type') != 'rss']
        new_blogs = non_rss_blogs + rss_sources
    else:
        # 合并模式：添加新源，跳过已存在的（按 URL 判断）
        existing_urls = {b.get('url') for b in existing_blogs}
        new_sources = [s for s in rss_sources if s.get('url') not in existing_urls]
        new_blogs = existing_blogs + new_sources

    config['blogs'] = new_blogs
    return config


def save_config(config: Dict, config_path: str):
    """保存配置到 YAML 文件

    Args:
        config: 配置字典
        config_path: 输出文件路径
    """
    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
    print(f"配置已保存到: {config_path}")


def main():
    parser = argparse.ArgumentParser(description='从 OPML 文件导入 RSS 源')
    parser.add_argument('--input', '-i', required=True, help='OPML 输入文件路径')
    parser.add_argument('--output', '-o', default='config.yaml', help='输出配置文件路径 (默认: config.yaml)')
    parser.add_argument('--replace', '-r', action='store_true', help='替换现有 RSS 源（默认合并）')
    args = parser.parse_args()

    # 解析 OPML
    print(f"解析 OPML 文件: {args.input}")
    rss_sources = parse_opml(args.input)

    if not rss_sources:
        print("未找到 RSS 源")
        sys.exit(1)

    print(f"发现 {len(rss_sources)} 个 RSS 源:")
    for source in rss_sources:
        print(f"  - {source['name']}: {source['url']}")

    # 加载现有配置
    config = load_config(args.output)
    existing_count = len([b for b in config.get('blogs', []) if b.get('type') == 'rss'])

    # 合并
    if args.replace:
        print(f"替换模式：移除 {existing_count} 个现有 RSS 源")
    else:
        print(f"合并模式：现有 {existing_count} 个 RSS 源")

    config = merge_rss_sources(config, rss_sources, replace=args.replace)

    # 显示合并结果
    final_rss_count = len([b for b in config['blogs'] if b.get('type') == 'rss'])
    print(f"最终 RSS 源数量: {final_rss_count}")

    # 保存
    save_config(config, args.output)


if __name__ == '__main__':
    main()