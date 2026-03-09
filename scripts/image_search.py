#!/root/anaconda3/bin/python3
"""
image_search.py - 可靠的图片搜索和下载工具
支持从 Bing 图片搜索下载高质量图片，带验证和重试机制。

用法:
  python3 /usr/local/bin/image_search.py "搜索关键词" [--limit 3] [--output /path/to/dir] [--min-size 10240]
"""

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import time
import urllib.parse
from pathlib import Path

import httpx
from bs4 import BeautifulSoup


# ─── 图片格式验证 ─────────────────────────────────────────────
IMAGE_SIGNATURES = {
    b'\xff\xd8\xff': 'jpg',
    b'\x89PNG\r\n\x1a\n': 'png',
    b'GIF87a': 'gif',
    b'GIF89a': 'gif',
    b'RIFF': 'webp',  # WebP starts with RIFF....WEBP
    b'BM': 'bmp',
}

def detect_image_format(data: bytes) -> str | None:
    """通过文件头检测图片格式"""
    if len(data) < 12:
        return None
    for sig, fmt in IMAGE_SIGNATURES.items():
        if data[:len(sig)] == sig:
            if fmt == 'webp':
                # WebP 需要额外检查 WEBP 标记
                if data[8:12] == b'WEBP':
                    return 'webp'
                continue
            return fmt
    return None


def get_image_dimensions(data: bytes, fmt: str) -> tuple[int, int] | None:
    """获取图片尺寸"""
    try:
        if fmt == 'png':
            if len(data) >= 24:
                w = struct.unpack('>I', data[16:20])[0]
                h = struct.unpack('>I', data[20:24])[0]
                return (w, h)
        elif fmt == 'jpg':
            # 简单的 JPEG 尺寸解析
            i = 2
            while i < len(data) - 9:
                if data[i] != 0xFF:
                    break
                marker = data[i+1]
                if marker == 0xC0 or marker == 0xC2:
                    h = struct.unpack('>H', data[i+5:i+7])[0]
                    w = struct.unpack('>H', data[i+7:i+9])[0]
                    return (w, h)
                length = struct.unpack('>H', data[i+2:i+4])[0]
                i += 2 + length
        elif fmt == 'gif':
            if len(data) >= 10:
                w = struct.unpack('<H', data[6:8])[0]
                h = struct.unpack('<H', data[8:10])[0]
                return (w, h)
    except Exception:
        pass
    return None


def validate_image(data: bytes, min_size: int = 5120) -> dict | None:
    """验证图片数据是否有效，返回图片信息或 None"""
    if len(data) < min_size:
        return None
    
    fmt = detect_image_format(data)
    if not fmt:
        return None
    
    dims = get_image_dimensions(data, fmt)
    
    return {
        'format': fmt,
        'size': len(data),
        'dimensions': dims,
    }


# ─── 搜索引擎 ─────────────────────────────────────────────────
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}


def search_bing_images(query: str, limit: int = 10) -> list[dict]:
    """从 Bing 图片搜索获取图片 URL 列表"""
    results = []
    encoded_q = urllib.parse.quote(query)
    url = f"https://cn.bing.com/images/search?q={encoded_q}&form=HDRSC3&first=1&tsc=ImageHoverTitle"
    
    try:
        with httpx.Client(timeout=15, follow_redirects=True, headers=HEADERS) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return results
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # 方法1: 从 <a class="iusc"> 标签中提取 m 属性（JSON 格式，包含原图 URL）
            for a_tag in soup.select('a.iusc'):
                m_attr = a_tag.get('m', '')
                if m_attr:
                    try:
                        m_data = json.loads(m_attr)
                        murl = m_data.get('murl', '')
                        turl = m_data.get('turl', '')
                        title = m_data.get('t', '')
                        if murl:
                            results.append({
                                'url': murl,
                                'thumbnail': turl,
                                'title': title,
                                'source': 'bing',
                            })
                    except json.JSONDecodeError:
                        pass
                if len(results) >= limit * 3:  # 获取更多候选
                    break
            
            # 方法2: 如果方法1没有结果，尝试从 img 标签提取
            if not results:
                for img in soup.select('img.mimg'):
                    src = img.get('src', '') or img.get('data-src', '')
                    if src and src.startswith('http'):
                        results.append({
                            'url': src,
                            'thumbnail': src,
                            'title': img.get('alt', ''),
                            'source': 'bing',
                        })
                    if len(results) >= limit * 3:
                        break
    except Exception as e:
        print(f"[WARN] Bing image search failed: {e}", file=sys.stderr)
    
    return results


def search_sogou_images(query: str, limit: int = 10) -> list[dict]:
    """从搜狗图片搜索获取图片 URL 列表"""
    results = []
    encoded_q = urllib.parse.quote(query)
    url = f"https://pic.sogou.com/pics?query={encoded_q}&mode=1"
    
    try:
        with httpx.Client(timeout=15, follow_redirects=True, headers=HEADERS) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return results
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # 搜狗图片结果在 script 中以 JSON 形式存在
            for script in soup.find_all('script'):
                text = script.string or ''
                if 'oriPicUrl' in text or 'picUrl' in text:
                    # 提取 JSON 数据
                    urls = re.findall(r'"(?:oriPicUrl|picUrl)"\s*:\s*"(https?://[^"]+)"', text)
                    for u in urls:
                        u = u.replace('\\/', '/')
                        results.append({
                            'url': u,
                            'thumbnail': u,
                            'title': query,
                            'source': 'sogou',
                        })
                        if len(results) >= limit * 3:
                            break
            
            # 备选：从 img 标签提取
            if not results:
                for img in soup.select('img[src*="http"]'):
                    src = img.get('src', '')
                    if src and ('sogoucdn' in src or 'sogou' in src):
                        results.append({
                            'url': src,
                            'thumbnail': src,
                            'title': img.get('alt', query),
                            'source': 'sogou',
                        })
                    if len(results) >= limit * 3:
                        break
    except Exception as e:
        print(f"[WARN] Sogou image search failed: {e}", file=sys.stderr)
    
    return results


def search_baidu_images(query: str, limit: int = 10) -> list[dict]:
    """从百度图片搜索获取图片 URL 列表"""
    results = []
    encoded_q = urllib.parse.quote(query)
    url = f"https://image.baidu.com/search/acjson?tn=resultjson_com&word={encoded_q}&pn=0&rn={limit*3}"
    
    try:
        headers = {**HEADERS, 'Accept': 'application/json'}
        with httpx.Client(timeout=15, follow_redirects=True, headers=headers) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return results
            
            try:
                data = resp.json()
            except Exception:
                # 百度有时返回非标准 JSON
                text = resp.text
                # 尝试修复
                text = re.sub(r"'", '"', text)
                try:
                    data = json.loads(text)
                except Exception:
                    return results
            
            for item in data.get('data', []):
                obj_url = item.get('objURL', '') or item.get('middleURL', '') or item.get('thumbURL', '')
                if obj_url:
                    results.append({
                        'url': obj_url,
                        'thumbnail': item.get('thumbURL', obj_url),
                        'title': item.get('fromPageTitleEnc', query),
                        'source': 'baidu',
                    })
                if len(results) >= limit * 3:
                    break
    except Exception as e:
        print(f"[WARN] Baidu image search failed: {e}", file=sys.stderr)
    
    return results


# ─── 图片下载 ─────────────────────────────────────────────────
def download_image(url: str, timeout: int = 20) -> bytes | None:
    """下载图片，返回字节数据或 None"""
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True, headers={
            'User-Agent': HEADERS['User-Agent'],
            'Accept': 'image/*,*/*;q=0.8',
            'Referer': url,
        }) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                content_type = resp.headers.get('content-type', '')
                # 排除明显不是图片的响应
                if 'text/html' in content_type or 'text/xml' in content_type:
                    return None
                return resp.content
    except Exception:
        pass
    return None


# ─── 主流程 ─────────────────────────────────────────────────
def search_and_download(query: str, limit: int = 3, output_dir: str = '/tmp/image_search', min_size: int = 10240) -> list[dict]:
    """搜索并下载图片，返回成功下载的图片信息列表"""
    os.makedirs(output_dir, exist_ok=True)
    
    # 从多个搜索引擎收集候选 URL
    print(f"[INFO] 正在搜索: {query}", file=sys.stderr)
    candidates = []
    
    # Bing 优先（中国大陆可访问，质量较高）
    bing_results = search_bing_images(query, limit)
    candidates.extend(bing_results)
    print(f"[INFO] Bing 找到 {len(bing_results)} 个候选", file=sys.stderr)
    
    # 百度图片
    baidu_results = search_baidu_images(query, limit)
    candidates.extend(baidu_results)
    print(f"[INFO] 百度 找到 {len(baidu_results)} 个候选", file=sys.stderr)
    
    # 搜狗图片
    sogou_results = search_sogou_images(query, limit)
    candidates.extend(sogou_results)
    print(f"[INFO] 搜狗 找到 {len(sogou_results)} 个候选", file=sys.stderr)
    
    if not candidates:
        print("[ERROR] 没有找到任何图片候选", file=sys.stderr)
        return []
    
    # 去重（基于 URL）
    seen_urls = set()
    unique_candidates = []
    for c in candidates:
        url = c['url']
        if url not in seen_urls:
            seen_urls.add(url)
            unique_candidates.append(c)
    
    print(f"[INFO] 去重后 {len(unique_candidates)} 个候选，开始下载验证...", file=sys.stderr)
    
    # 下载并验证
    downloaded = []
    for i, candidate in enumerate(unique_candidates):
        if len(downloaded) >= limit:
            break
        
        url = candidate['url']
        print(f"[INFO] 下载 [{i+1}/{len(unique_candidates)}]: {url[:80]}...", file=sys.stderr)
        
        data = download_image(url)
        if data is None:
            print(f"[WARN] 下载失败", file=sys.stderr)
            continue
        
        # 验证图片
        info = validate_image(data, min_size)
        if info is None:
            print(f"[WARN] 图片验证失败 (size={len(data)}, 可能不是有效图片)", file=sys.stderr)
            continue
        
        # 生成文件名
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        filename = f"img_{len(downloaded)+1}_{url_hash}.{info['format']}"
        filepath = os.path.join(output_dir, filename)
        
        # 保存
        with open(filepath, 'wb') as f:
            f.write(data)
        
        dims_str = f"{info['dimensions'][0]}x{info['dimensions'][1]}" if info['dimensions'] else "unknown"
        print(f"[OK] 保存: {filepath} ({info['format']}, {info['size']} bytes, {dims_str})", file=sys.stderr)
        
        downloaded.append({
            'path': filepath,
            'url': url,
            'format': info['format'],
            'size': info['size'],
            'dimensions': dims_str,
            'title': candidate.get('title', ''),
            'source': candidate.get('source', ''),
        })
    
    return downloaded


def main():
    parser = argparse.ArgumentParser(description='图片搜索和下载工具')
    parser.add_argument('query', help='搜索关键词')
    parser.add_argument('--limit', type=int, default=3, help='下载图片数量 (默认: 3)')
    parser.add_argument('--output', default='/tmp/image_search', help='输出目录')
    parser.add_argument('--min-size', type=int, default=10240, help='最小图片大小(字节, 默认: 10240)')
    parser.add_argument('--json', action='store_true', help='以 JSON 格式输出结果')
    
    args = parser.parse_args()
    
    results = search_and_download(
        query=args.query,
        limit=args.limit,
        output_dir=args.output,
        min_size=args.min_size,
    )
    
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        if results:
            print(f"\n成功下载 {len(results)} 张图片:")
            for r in results:
                print(f"  - {r['path']} ({r['format']}, {r['size']} bytes, {r['dimensions']}, from {r['source']})")
        else:
            print("\n未能下载任何有效图片")
    
    return 0 if results else 1


if __name__ == '__main__':
    sys.exit(main())
