"""图表生成服务 - 使用matplotlib生成饼图、柱状图、直方图"""
import os
import uuid
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import rcParams
from utils.logger import get_logger

logger = get_logger(__name__)

# 中文字体配置（按优先级降级）
rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'DejaVu Sans']
rcParams['axes.unicode_minus'] = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHART_DIR = os.path.join(BASE_DIR, 'static', 'charts')
os.makedirs(CHART_DIR, exist_ok=True)


def _new_filename() -> str:
    return f"chart_{uuid.uuid4().hex[:10]}.png"


def _chart_url(filename: str) -> str:
    return f"/static/charts/{filename}"


def generate_pie_chart(labels: list, values: list, title: str, colors: list = None) -> dict:
    """生成饼图，返回 {"image_url": ..., "title": ...}"""
    filename = _new_filename()
    filepath = os.path.join(CHART_DIR, filename)

    fig, ax = plt.subplots(figsize=(8, 6))
    default_colors = colors or ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD']
    wedges, texts, autotexts = ax.pie(
        values, labels=labels, autopct='%1.1f%%',
        colors=default_colors[:len(labels)],
        startangle=90, pctdistance=0.85
    )
    for t in autotexts:
        t.set_fontsize(12)
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.legend(wedges, [f'{l} ({v})' for l, v in zip(labels, values)],
              title="分类", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1))

    plt.tight_layout()
    fig.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close(fig)

    url = _chart_url(filename)
    logger.info(f"饼图生成: {title} -> {url}")
    return {"image_url": url, "title": title, "chart_type": "pie"}


def generate_bar_chart(categories: list, values: list, title: str,
                       xlabel: str = "", ylabel: str = "",
                       color: str = '#4ECDC4', horizontal: bool = False) -> dict:
    """生成柱状图（或水平条形图），返回 {"image_url": ..., "title": ...}"""
    filename = _new_filename()
    filepath = os.path.join(CHART_DIR, filename)

    fig, ax = plt.subplots(figsize=(10, 6))

    if horizontal:
        bars = ax.barh(categories, values, color=color, edgecolor='white', height=0.6)
        ax.set_xlabel(ylabel, fontsize=12)
        ax.set_ylabel(xlabel, fontsize=12)
        for bar, v in zip(bars, values):
            ax.text(bar.get_width() + max(values) * 0.01, bar.get_y() + bar.get_height() / 2,
                    str(round(v, 1)), va='center', fontsize=10)
    else:
        bars = ax.bar(categories, values, color=color, edgecolor='white', width=0.6)
        ax.set_xlabel(xlabel, fontsize=12)
        ax.set_ylabel(ylabel, fontsize=12)
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(values) * 0.01,
                    str(round(v, 1)), ha='center', fontsize=10)

    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.grid(axis='y', alpha=0.3)
    plt.xticks(rotation=30 if not horizontal else 0)
    plt.tight_layout()
    fig.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close(fig)

    url = _chart_url(filename)
    logger.info(f"柱状图生成: {title} -> {url}")
    return {"image_url": url, "title": title, "chart_type": "bar"}


def generate_histogram(data: list, bins: int, title: str,
                       xlabel: str = "", color: str = '#45B7D1') -> dict:
    """生成直方图，返回 {"image_url": ..., "title": ...}"""
    filename = _new_filename()
    filepath = os.path.join(CHART_DIR, filename)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(data, bins=bins, color=color, edgecolor='white', alpha=0.8)
    ax.set_xlabel(xlabel, fontsize=12)
    ax.set_ylabel("人数", fontsize=12)
    ax.set_title(title, fontsize=16, fontweight='bold')
    ax.grid(axis='y', alpha=0.3)

    if data:
        stats_text = f"均值: {sum(data)/len(data):.1f}\n最高: {max(data)}\n最低: {min(data)}"
        ax.text(0.98, 0.95, stats_text, transform=ax.transAxes,
                fontsize=10, verticalalignment='top', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    plt.tight_layout()
    fig.savefig(filepath, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close(fig)

    url = _chart_url(filename)
    logger.info(f"直方图生成: {title} -> {url}")
    return {"image_url": url, "title": title, "chart_type": "histogram"}
