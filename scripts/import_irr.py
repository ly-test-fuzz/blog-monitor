#!/usr/bin/env python3
"""IRR 导入工具 - 从 irreader .irr 文件导入订阅源到 config.yaml"""
import argparse
import json
import yaml
import sys
import os
from typing import List, Dict


def parse_irr(irr_path: str) -> List[Dict]:
    """解析 IRR 文件，提取订阅源信息

    Args:
        irr_path: IRR 文件路径

    Returns:
        订阅源列表，每个源包含 name, url, type, css_selector 等字段
    """
    with open(irr_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    sources = []
    targets = data.get('targets', [])

    for target in targets:
        name = target.get('name', 'Unknown')
        source_url = target.get('source_url', '')
        target_type = target.get('type', 0)  # 0=HTML, 1=RSS
        csser = target.get('csser', '')  # CSS 选择器

        if not source_url:
            continue

        # 转换类型
        if target_type == 1:
            blog_type = 'rss'
        else:
            blog_type = 'html'

        source = {
            'name': name,
            'url': source_url,
            'type': blog_type,
            'enabled': True
        }

        # HTML 类型需要 CSS 选择器
        if blog_type == 'html' and csser:
            source['css_selector'] = csser

        sources.append(source)

    return sources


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


def merge_sources(config: Dict, sources: List[Dict], replace: bool = False) -> Dict:
    """合并订阅源到配置

    Args:
        config: 现有配置
        sources: 新订阅源列表
        replace: 是否替换现有源

    Returns:
        合并后的配置
    """
    existing_blogs = config.get('blogs', [])

    if replace:
        # 替换模式：移除所有通过 type 字段导入的源，保留手动注册的爬虫
        manual_blogs = [b for b in existing_blogs if not b.get('type')]
        new_blogs = manual_blogs + sources
    else:
        # 合并模式：添加新源，跳过已存在的（按 URL 判断）
        existing_urls = {b.get('url') for b in existing_blogs}
        new_sources = [s for s in sources if s.get('url') not in existing_urls]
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
    parser = argparse.ArgumentParser(description='从 IRR 文件导入订阅源')
    parser.add_argument('--input', '-i', required=True, help='IRR 输入文件路径 (.irr)')
    parser.add_argument('--output', '-o', default='config.yaml', help='输出配置文件路径 (默认: config.yaml)')
    parser.add_argument('--replace', '-r', action='store_true', help='替换现有导入源（默认合并）')
    parser.add_argument('--dry-run', '-n', action='store_true', help='仅显示导入结果，不写入文件')
    args = parser.parse_args()

    # 解析 IRR
    print(f"解析 IRR 文件: {args.input}")
    sources = parse_irr(args.input)

    if not sources:
        print("未找到订阅源")
        sys.exit(1)

    # 分类统计
    rss_count = len([s for s in sources if s['type'] == 'rss'])
    html_count = len([s for s in sources if s['type'] == 'html'])

    print(f"发现 {len(sources)} 个订阅源:")
    print(f"  - RSS 源: {rss_count}")
    print(f"  - HTML 源: {html_count}")

    print("\n订阅源列表:")
    for source in sources:
        type_label = source['type'].upper()
        css_info = f" [CSS: {source.get('css_selector', 'N/A')[:50]}...]" if source['type'] == 'html' else ""
        print(f"  [{type_label}] {source['name']}: {source['url']}{css_info}")

    if args.dry_run:
        print("\n(dry-run 模式：不写入文件)")
        sys.exit(0)

    # 加载现有配置
    config = load_config(args.output)
    existing_imported = len([b for b in config.get('blogs', []) if b.get('type')])

    # 合并
    if args.replace:
        print(f"\n替换模式：移除 {existing_imported} 个现有导入源")
    else:
        print(f"\n合并模式：现有 {existing_imported} 个导入源")

    config = merge_sources(config, sources, replace=args.replace)

    # 显示合并结果
    final_blogs = config.get('blogs', [])
    print(f"最终订阅源数量: {len(final_blogs)}")

    # 保存
    save_config(config, args.output)


if __name__ == '__main__':
    main()