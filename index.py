import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
import json
from datetime import datetime
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import List, Dict, Optional
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

@dataclass
class ScrapingConfig:
    """Configuration for each website's scraping strategy"""
    base_url: str
    language: str
    article_selectors: List[str]
    title_selectors: List[str]
    content_selectors: List[str]
    date_selectors: List[str]
    category_selectors: List[str] = None
    section_paths: List[str] = None
    custom_headers: Dict = None
    requires_js: bool = False
    rate_limit: float = 1.0

class UniversalWebScraper:
    def __init__(self):
        self.session = requests.Session()
        self.scraped_data = {}
        self.failed_sites = []
      
        # Updated user agents for 2025 to improve success rate
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:130.0) Gecko/20100101 Firefox/130.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 14.6; rv:130.0) Gecko/20100101 Firefox/130.0',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Edge/128.0.0.0',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Mobile/15E148 Safari/604.1'
        ]
      
        self.configs = self._initialize_all_configs()

    def _initialize_all_configs(self) -> Dict[str, ScrapingConfig]:
        """Initialize scraping configurations for exactly 40 websites"""
        common_sections = ['/news', '/world', '/politics', '/business', '/technology', '/economy', '/articles', '/blog']
        return {
            # English News & Blogs (25 sites)
            'cnn.com': ScrapingConfig(
                base_url='https://www.cnn.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', 'a[href*="/2026/"]', 'a[data-zjs="fave_btn_target"]', 'a.container__link', 'a[data-analytics]'],
                title_selectors=['h1', '.headline', '.pg-headline', 'h1[data-editable="headline"]', 'h1#maincontent'],
                content_selectors=['.zn-body__paragraph', 'div[data-component="text-block"]', '.article__content', '.l-container', '.article-body', '.text'],
                date_selectors=['meta[property="article:published_time"]', 'meta[itemprop="datePublished"]', 'time[datetime]', '.timestamp'],
                section_paths=common_sections,
                rate_limit=1.5
            ),
          
            'bbc.com': ScrapingConfig(
                base_url='https://www.bbc.com',
                language='en',
                article_selectors=['a[href*="/news/"]', 'a[href*="/articles/"]', 'a[data-testid*="internal-link"]', 'a[href*="/reel/"]', 'a.gs-c-promo-heading'],
                title_selectors=['h1', '.story-headline', '#main-heading', 'h1[data-testid="headline"]', 'h1#main-content'],
                content_selectors=['div[data-component="text-block"]', '.story-body', 'main', '[data-component="text-block"]', '.article-body'],
                date_selectors=['time[datetime]', 'meta[property="article:published_time"]', '[data-testid="timestamp"]', '.date'],
                section_paths=common_sections,
                rate_limit=1.0
            ),
          
            'nytimes.com': ScrapingConfig(
                base_url='https://www.nytimes.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', 'a[href*="nytimes.com/2024"]', 'a[href*="nytimes.com/2025"]', 'a.story-link', 'a[href*="/section/"]'],
                title_selectors=['h1', '.headline', 'h1[data-test-id="headline"]', '.css-1xl1j3l', 'h1.title'],
                content_selectors=['section[name="articleBody"]', '.StoryBodyCompanionColumn', '.css-1r6hrjk', 'section', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', 'meta[name="pdate"]', 'time'],
                section_paths=common_sections + ['/section/us', '/section/world'],
                rate_limit=2.0
            ),
          
            'theguardian.com': ScrapingConfig(
                base_url='https://www.theguardian.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', 'a[data-link-name="article"]', 'a.u-faux-block-link__overlay'],
                title_selectors=['h1', '.content__headline', 'h1[data-gu-name="headline"]', 'h1.js-headline-text'],
                content_selectors=['.content__article-body', '.prose', '.article-body-commercial-selector', '.dcr-185kcx9'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.content__dateline time', '.dcr-18s6q28'],
                section_paths=common_sections,
                rate_limit=1.0
            ),
          
            'reuters.com': ScrapingConfig(
                base_url='https://www.reuters.com',
                language='en',
                article_selectors=['a[href*="/world/"]', 'a[href*="/business/"]', 'a[href*="/technology/"]', 'a[data-testid="Heading"]', 'a.media-story-card__heading'],
                title_selectors=['h1', '.ArticleHeader_headline', '[data-testid="Heading"]', 'h1.text__text__1FZLe'],
                content_selectors=['.StandardArticleBody_body', '.PaywallToaster_container', '[data-testid="paragraph"]', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '[data-testid="AuthorByline"] time', '.date-line'],
                section_paths=common_sections,
                rate_limit=1.5
            ),
          
            'washingtonpost.com': ScrapingConfig(
                base_url='https://www.washingtonpost.com',
                language='en',
                article_selectors=['a[data-pb-field="headline"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]', 'a[data-qa="teaser-link"]'],
                title_selectors=['h1', '[data-pb-field="headline"]', '.headline', 'h1[data-qa="headline"]'],
                content_selectors=['.article-body', '[data-pb-field="body"]', '.wpds-c-cYdRxM', '.font--body'],
                date_selectors=['meta[property="article:published_time"]', '[data-pb-field="date_published"]', 'time[datetime]'],
                section_paths=common_sections,
                rate_limit=2.0
            ),
          
            'forbes.com': ScrapingConfig(
                base_url='https://www.forbes.com',
                language='en',
                article_selectors=['a[href*="/sites/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]', 'a[data-ga-track]'],
                title_selectors=['h1', '.article-headline', '.fs-headline', 'h1.headline'],
                content_selectors=['.article-body', '.entry-content', '.article-wrap', '.bodyContainer'],
                date_selectors=['meta[property="article:published_time"]', 'time', '.fs-date', '.date'],
                section_paths=common_sections + ['/innovation', '/money'],
                rate_limit=2.0
            ),
          
            'techcrunch.com': ScrapingConfig(
                base_url='https://techcrunch.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.post-block__title__link', 'a.post-title__link'],
                title_selectors=['h1', '.article__title', '.post-block__title', 'h1.wp-block-post-title'],
                content_selectors=['.article-content', '.entry-content', '.post-block__content', '.wp-block-post-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.full-date-time', '.wp-block-post-date'],
                section_paths=common_sections,
                rate_limit=1.0
            ),
          
            'thenextweb.com': ScrapingConfig(
                base_url='https://thenextweb.com',
                language='en',
                article_selectors=['a[href*="/news/"]', 'a[href*="/story/"]', 'a.post-link'],
                title_selectors=['h1', '.post-title', '.story-title', 'h1.entry-title'],
                content_selectors=['.post-content', '.story-content', '.c-content', '.entry-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.post-date'],
                section_paths=common_sections,
                rate_limit=1.0
            ),
          
            'medium.com': ScrapingConfig(
                base_url='https://medium.com',
                language='en',
                article_selectors=['a[href*="/@"]', 'a[data-action="open-post"]', 'a[href*="/p/"]', 'a[href*="medium.com/"]'],
                title_selectors=['h1', '.graf--title', '[data-testid="storyTitle"]', 'h1.pw-post-title'],
                content_selectors=['.section-inner', '.graf--p', '.pw-post-body-paragraph', '.postArticle-content'],
                date_selectors=['meta[property="article:published_time"]', 'time', '[data-testid="storyPublishDate"]', '.pw-published-date'],
                section_paths=['/tag/technology', '/tag/news'],
                rate_limit=1.5
            ),
          
            'dev.to': ScrapingConfig(
                base_url='https://dev.to',
                language='en',
                article_selectors=['a[href*="/"]', '.crayons-story__title a', 'a.story-link'],
                title_selectors=['h1', '.crayons-article__header h1', '#article-title', 'h1.crayons-article__title'],
                content_selectors=['.crayons-article__main', '.article-body', '#article-body', '.crayons-article__body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.crayons-article__header time'],
                section_paths=common_sections,
                rate_limit=1.0
            ),
          
            'mashable.com': ScrapingConfig(
                base_url='https://mashable.com',
                language='en',
                article_selectors=['a[href*="/article/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]', 'a.title'],
                title_selectors=['h1', '.title-lg', '.article-title', 'h1.title'],
                content_selectors=['.article-content', '.blueprint-article', '.content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.timestamp'],
                section_paths=common_sections,
                rate_limit=1.0
            ),
          
            'wsj.com': ScrapingConfig(
                base_url='https://www.wsj.com',
                language='en',
                article_selectors=['a[href*="/articles/"]', 'a[href*="/story/"]', 'a.wsj-headline-link'],
                title_selectors=['h1', '.headline', '.wsj-article-headline', 'h1.wsj-article-headline'],
                content_selectors=['.article-content', '.article-body', '.wsj-snippet-body', '.wsj-article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.timestamp'],
                section_paths=common_sections + ['/us-news', '/world'],
                rate_limit=2.5
            ),
          
            'wired.com': ScrapingConfig(
                base_url='https://www.wired.com',
                language='en',
                article_selectors=['a[href*="/story/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]', 'a.summary-item__hed-link'],
                title_selectors=['h1', '.headline', '.content-header__hed', 'h1.content-header__row'],
                content_selectors=['.article__chunks', '.content__body', '.body__inner-container', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.content-header__publish-date'],
                section_paths=common_sections,
                rate_limit=1.5
            ),

            'npr.org': ScrapingConfig(
                base_url='https://www.npr.org',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.story-link', 'a[data-analytics]'],
                title_selectors=['h1', '.storytitle', '.story-title', 'h1.title'],
                content_selectors=['.storytext', '.story-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.dateblock'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'vox.com': ScrapingConfig(
                base_url='https://www.vox.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.c-entry-box--compact__title a'],
                title_selectors=['h1', '.c-page-title', '.entry-title'],
                content_selectors=['.c-entry-content', '.entry-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.c-byline time'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'bloomberg.com': ScrapingConfig(
                base_url='https://www.bloomberg.com',
                language='en',
                article_selectors=['a[href*="/news/articles/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.headline__3a97424275', '.story-title'],
                content_selectors=['.body-content', '.story-body', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=common_sections + ['/markets', '/technology'],
                rate_limit=2.0
            ),

            'seekingalpha.com': ScrapingConfig(
                base_url='https://seekingalpha.com',
                language='en',
                article_selectors=['a[href*="/article/"]', 'a[href*="/news/"]', '.article-link'],
                title_selectors=['h1', '.article-title', '[data-test-id="post-title"]'],
                content_selectors=['.article-content', '.paywall-full-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=common_sections,
                rate_limit=1.5
            ),

            'engadget.com': ScrapingConfig(
                base_url='https://www.engadget.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.article-link', 'a[data-ylk]'],
                title_selectors=['h1', '.article-title', '.headline', 'h1.Mt-5'],
                content_selectors=['.article-text', '.caas-body', '.article-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.caas-attr-time'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'theverge.com': ScrapingConfig(
                base_url='https://www.theverge.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', 'a.group-hover'],
                title_selectors=['h1', '.duet--article--article-title', '.c-page-title'],
                content_selectors=['.duet--article--article-body-component', '.c-entry-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.c-byline time'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'ft.com': ScrapingConfig(
                base_url='https://www.ft.com',
                language='en',
                article_selectors=['a[href*="/content/"]', 'a[data-trackable="heading-link"]'],
                title_selectors=['h1', '.article__title', 'h1.o-typography-headline--large'],
                content_selectors=['.article__content-body', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=common_sections + ['/markets', '/world'],
                rate_limit=2.0
            ),

            'arstechnica.com': ScrapingConfig(
                base_url='https://arstechnica.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', 'a.overlay-link'],
                title_selectors=['h1', '.article-title', '.post-title'],
                content_selectors=['.article-content', '.post-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'cnet.com': ScrapingConfig(
                base_url='https://www.cnet.com',
                language='en',
                article_selectors=['a[href*="/news/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.c-head_title', '.article-title'],
                content_selectors=['.c-shortcodeListicle_item', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'slashdot.org': ScrapingConfig(
                base_url='https://slashdot.org',
                language='en',
                article_selectors=['a[href*="/story/"]', '.story-title a'],
                title_selectors=['h1', '.story-title', 'h2.story'],
                content_selectors=['.story-text', '.intro', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]', '.story-details time'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            'huffpost.com': ScrapingConfig(
                base_url='https://www.huffpost.com',
                language='en',
                article_selectors=['a[href*="/entry/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.headline', '.entry-title'],
                content_selectors=['.entry-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=common_sections,
                rate_limit=1.0
            ),

            # Arabic News & Blogs (10 sites)
            'aljazeera.net': ScrapingConfig(
                base_url='https://www.aljazeera.net',
                language='ar',
                article_selectors=['a[href*="/news/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.article-title', '.post-title'],
                content_selectors=['.article-content', '.post-content', '.wysiwyg'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/politics', '/economy'],
                rate_limit=1.5
            ),

            'skynewsarabia.com': ScrapingConfig(
                base_url='https://www.skynewsarabia.com',
                language='ar',
                article_selectors=['a[href*="/web/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.article-title', '.headline'],
                content_selectors=['.article-content', '.content-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/web', '/politics', '/economy'],
                rate_limit=1.5
            ),

            'alarabiya.net': ScrapingConfig(
                base_url='https://www.alarabiya.net',
                language='ar',
                article_selectors=['a[href*="/articles/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.article-title', '.headline'],
                content_selectors=['.article-content', '.article-text'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/ar', '/politics', '/economy'],
                rate_limit=1.5
            ),

            'akhbaar24.com': ScrapingConfig(
                base_url='https://www.akhbaar24.com',
                language='ar',
                article_selectors=['a[href*="/news/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.news-title', '.article-title'],
                content_selectors=['.news-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/politics', '/economy'],
                rate_limit=1.5
            ),

            'middle-east-online.com': ScrapingConfig(
                base_url='https://middle-east-online.com',
                language='ar',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.article-link'],
                title_selectors=['h1', '.article-title', '.headline'],
                content_selectors=['.article-content', '.content-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/politics', '/economy'],
                rate_limit=1.5
            ),

            'thenationalnews.com': ScrapingConfig(
                base_url='https://www.thenationalnews.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.article-link'],
                title_selectors=['h1', '.article-title', '.headline'],
                content_selectors=['.article-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/world', '/business'],
                rate_limit=1.5
            ),

            'arabic.cnn.com': ScrapingConfig(
                base_url='https://arabic.cnn.com',
                language='ar',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.article-link'],
                title_selectors=['h1', '.article-title', '.headline'],
                content_selectors=['.article-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/middle-east', '/world', '/business'],
                rate_limit=1.5
            ),

            'bbc.com/arabic': ScrapingConfig(
                base_url='https://www.bbc.com/arabic',
                language='ar',
                article_selectors=['a[href*="/articles/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.story-title', 'h1[data-testid="headline"]'],
                content_selectors=['.story-body', '.article-content'],
                date_selectors=['time[datetime]', 'meta[property="article:published_time"]'],
                section_paths=['/news', '/world', '/business'],
                rate_limit=1.0
            ),

            'masaar.com': ScrapingConfig(
                base_url='https://www.masaar.com',
                language='ar',
                article_selectors=['a[href*="/article/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.article-title', '.post-title'],
                content_selectors=['.article-content', '.post-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/technology', '/business'],
                rate_limit=1.5
            ),

            '9elp.com': ScrapingConfig(
                base_url='https://9elp.com',
                language='en',
                article_selectors=['a[href*="/article/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.article-title', '.post-title'],
                content_selectors=['.article-content', '.post-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/tech', '/business'],
                rate_limit=1.5
            ),

            # Russian News & Blogs (5 sites)
            'rt.com': ScrapingConfig(
                base_url='https://www.rt.com',
                language='en',
                article_selectors=['a[href*="/news/"]', 'a[href*="/2024/"]', 'a[href*="/2025/"]'],
                title_selectors=['h1', '.article__title', '.headline'],
                content_selectors=['.article__text', '.article-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/business', '/sport'],
                rate_limit=1.5
            ),

            'tass.com': ScrapingConfig(
                base_url='https://tass.com',
                language='en',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.news-link'],
                title_selectors=['h1', '.news-title', '.article-title'],
                content_selectors=['.news-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/world', '/politics', '/economy'],
                rate_limit=1.5
            ),

            'rbc.ru': ScrapingConfig(
                base_url='https://www.rbc.ru',
                language='ru',
                article_selectors=['a[href*="/2024/"]', 'a[href*="/2025/"]', '.news-link'],
                title_selectors=['h1', '.article__title', '.news-title'],
                content_selectors=['.article__text', '.news-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/politics', '/economics', '/business'],
                rate_limit=1.5
            ),

            'meduza.io': ScrapingConfig(
                base_url='https://meduza.io/en',
                language='en',
                article_selectors=['a[href*="/feature/"]', 'a[href*="/news/"]', 'a[href*="/2024/"]'],
                title_selectors=['h1', '.GeneralMaterial-title', '.article-title'],
                content_selectors=['.GeneralMaterial-body', '.article-content'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/feature', '/politics'],
                rate_limit=1.5
            ),

            'echo.msk.ru': ScrapingConfig(
                base_url='https://www.echo.msk.ru',
                language='ru',
                article_selectors=['a[href*="/blog/"]', 'a[href*="/news/"]', 'a[href*="/2024/"]'],
                title_selectors=['h1', '.news-title', '.article-title'],
                content_selectors=['.news-content', '.article-body'],
                date_selectors=['meta[property="article:published_time"]', 'time[datetime]'],
                section_paths=['/news', '/politics', '/programs'],
                rate_limit=1.5
            )
        }

    def _clean_and_filter_content(self, content_elements):
        """Enhanced content cleaning focusing on paragraph tags and filtering ads/noise"""
        if not content_elements:
            return ""

        clean_paragraphs = []
        
        # Patterns to identify and filter out unwanted content
        ad_patterns = [
            r'click here', r'advertisement', r'sponsored', r'subscribe', r'newsletter',
            r'read more', r'continue reading', r'follow us', r'share this', r'related articles',
            r'trending now', r'most popular', r'recommended', r'you may also like',
            r'sign up', r'login', r'register', r'download app', r'get notifications'
        ]
        
        combined_ad_pattern = re.compile('|'.join(ad_patterns), re.IGNORECASE)
        
        for element in content_elements:
            # Find all paragraph tags within this element
            paragraphs = element.find_all('p')
            
            if not paragraphs:
                # If no p tags found, treat the element itself as potential content
                paragraphs = [element]
            
            for p in paragraphs:
                # Get text including nested elements like spans, strong, em, etc.
                paragraph_text = p.get_text(separator=' ', strip=True)
                
                if not paragraph_text:
                    continue
                
                # Filter out very short paragraphs (likely navigation/ads)
                if len(paragraph_text) < 30:
                    continue
                
                # Filter out paragraphs with excessive links (likely navigation)
                if len(p.find_all('a')) > 2 and len(paragraph_text) < 100:
                    continue
                
                # Filter out paragraphs with excessive uppercase (likely headers/ads)
                if len(re.findall(r'[A-Z]', paragraph_text)) / max(len(paragraph_text), 1) > 0.5:
                    continue
                
                # Filter out ad-related content
                if combined_ad_pattern.search(paragraph_text):
                    continue
                
                # Filter out paragraphs that are mostly numbers/dates/metadata
                if len(re.findall(r'\d', paragraph_text)) / max(len(paragraph_text), 1) > 0.3:
                    continue
                
                # Clean the text
                cleaned_text = re.sub(r'\s+', ' ', paragraph_text)
                cleaned_text = re.sub(r'[^\w\s\.,!?;:\-\'"()]', '', cleaned_text)
                
                if len(cleaned_text.strip()) >= 30:  # Minimum length for meaningful content
                    clean_paragraphs.append(cleaned_text.strip())
        
        return ' '.join(clean_paragraphs)

    def _scrape_article_content(self, url: str, config: ScrapingConfig) -> Dict:
        """Enhanced article content extraction focusing on paragraph tags"""
        try:
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
            
            if config.custom_headers:
                headers.update(config.custom_headers)

            response = self.session.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract title
            title = ""
            for selector in config.title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    break
            
            # Extract content using enhanced paragraph-focused method
            content_elements = []
            for selector in config.content_selectors:
                elements = soup.select(selector)
                if elements:
                    content_elements.extend(elements)
                    break
            
            content = self._clean_and_filter_content(content_elements)
            
            # Extract date
            publish_date = ""
            for selector in config.date_selectors:
                date_elem = soup.select_one(selector)
                if date_elem:
                    if date_elem.get('content'):
                        publish_date = date_elem.get('content')
                    elif date_elem.get('datetime'):
                        publish_date = date_elem.get('datetime')
                    else:
                        publish_date = date_elem.get_text(strip=True)
                    break
            
            # Extract category if configured
            category = ""
            if config.category_selectors:
                for selector in config.category_selectors:
                    cat_elem = soup.select_one(selector)
                    if cat_elem:
                        category = cat_elem.get_text(strip=True)
                        break
            
            return {
                'url': url,
                'title': title,
                'content': content,
                'publish_date': publish_date,
                'category': category,
                'language': config.language,
                'word_count': len(content.split()) if content else 0,
                'scraped_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error scraping article {url}: {str(e)}")
            return None

    def _get_article_links(self, base_url: str, config: ScrapingConfig) -> List[str]:
        """Get article links from homepage and section pages"""
        all_links = set()
        
        # Try homepage first
        try:
            links = self._extract_links_from_page(base_url, config)
            all_links.update(links)
            logging.info(f"Found {len(links)} links from homepage of {base_url}")
        except Exception as e:
            logging.error(f"Error getting homepage links from {base_url}: {str(e)}")
        
        # Try section pages if configured
        if config.section_paths:
            for section in config.section_paths[:3]:  # Limit to first 3 sections
                section_url = urljoin(base_url, section)
                try:
                    links = self._extract_links_from_page(section_url, config)
                    all_links.update(links)
                    logging.info(f"Found {len(links)} links from {section_url}")
                    time.sleep(config.rate_limit)  # Rate limiting
                except Exception as e:
                    logging.warning(f"Error getting links from {section_url}: {str(e)}")
        
        return list(all_links)[:20]  # Limit to 20 articles per site

    def _extract_links_from_page(self, url: str, config: ScrapingConfig) -> List[str]:
        """Extract article links from a page"""
        headers = {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }
        
        if config.custom_headers:
            headers.update(config.custom_headers)

        response = self.session.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        links = set()
        
        for selector in config.article_selectors:
            elements = soup.select(selector)
            for elem in elements:
                href = elem.get('href')
                if href:
                    full_url = urljoin(url, href)
                    # Basic validation
                    if self._is_valid_article_url(full_url, config.base_url):
                        links.add(full_url)
        
        return list(links)

    def _is_valid_article_url(self, url: str, base_domain: str) -> bool:
        """Validate if URL is likely an article"""
        try:
            parsed = urlparse(url)
            
            # Must be from same domain
            if base_domain.replace('https://', '').replace('http://', '') not in parsed.netloc:
                return False
            
            # Filter out unwanted paths
            excluded_paths = [
                '/tag/', '/category/', '/author/', '/search/', '/archive/',
                '/login', '/register', '/subscribe', '/newsletter', '/contact',
                '/about', '/privacy', '/terms', '/sitemap', '/rss'
            ]
            
            path_lower = parsed.path.lower()
            if any(excluded in path_lower for excluded in excluded_paths):
                return False
            
            # Must have reasonable path length
            if len(parsed.path) < 5 or len(parsed.path) > 200:
                return False
                
            return True
            
        except Exception:
            return False

    def scrape_all_sites(self, max_workers: int = 5) -> Dict:
        """Scrape all configured websites with improved paragraph extraction"""
        logging.info(f"Starting scraping of {len(self.configs)} websites...")
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_site = {}
            
            for domain, config in self.configs.items():
                future = executor.submit(self._scrape_single_site, domain, config)
                future_to_site[future] = domain
            
            for future in as_completed(future_to_site):
                domain = future_to_site[future]
                try:
                    result = future.result()
                    if result:
                        self.scraped_data[domain] = result
                        logging.info(f"✓ Successfully scraped {domain}: {len(result)} articles")
                    else:
                        self.failed_sites.append(domain)
                        logging.error(f"✗ Failed to scrape {domain}")
                except Exception as e:
                    self.failed_sites.append(domain)
                    logging.error(f"✗ Exception scraping {domain}: {str(e)}")
        
        return self.scraped_data

    def _scrape_single_site(self, domain: str, config: ScrapingConfig) -> List[Dict]:
        """Scrape a single website"""
        try:
            # Get article links
            article_links = self._get_article_links(config.base_url, config)
            
            if not article_links:
                logging.warning(f"No article links found for {domain}")
                return []
            
            articles = []
            
            # Scrape each article
            for url in article_links[:10]:  # Limit to 10 articles per site for now
                try:
                    article_data = self._scrape_article_content(url, config)
                    if article_data and article_data.get('content'):
                        articles.append(article_data)
                    
                    time.sleep(config.rate_limit)  # Rate limiting
                    
                except Exception as e:
                    logging.warning(f"Error scraping article {url}: {str(e)}")
                    continue
            
            return articles
            
        except Exception as e:
            logging.error(f"Error scraping site {domain}: {str(e)}")
            return []

    def save_results(self, filename: str = 'scraped_news_data.json'):
        """Save scraped data to JSON file"""
        try:
            # Prepare summary statistics
            total_articles = sum(len(articles) for articles in self.scraped_data.values())
            
            output_data = {
                'scraping_summary': {
                    'total_sites_attempted': len(self.configs),
                    'successful_sites': len(self.scraped_data),
                    'failed_sites': len(self.failed_sites),
                    'total_articles_scraped': total_articles,
                    'scraping_timestamp': datetime.now().isoformat(),
                    'failed_site_list': self.failed_sites
                },
                'scraped_data': self.scraped_data
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            
            logging.info(f"Results saved to {filename}")
            logging.info(f"Summary: {len(self.scraped_data)}/{len(self.configs)} sites successful, {total_articles} total articles")
            
        except Exception as e:
            logging.error(f"Error saving results: {str(e)}")

# Usage example
if __name__ == "__main__":
    scraper = UniversalWebScraper()
    
    # Run the scraper
    results = scraper.scrape_all_sites(max_workers=3)
    
    # Save results
    scraper.save_results('enhanced_news_scraping_results.json')
    
    # Print summary
    print(f"\nScraping completed!")
    print(f"Successful sites: {len(scraper.scraped_data)}")
    print(f"Failed sites: {len(scraper.failed_sites)}")
    if scraper.failed_sites:
        print(f"Failed sites: {', '.join(scraper.failed_sites)}")