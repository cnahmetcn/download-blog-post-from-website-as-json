# Geliştirilmiş web Blog Scraper - Tüm blog yazılarını indirir
import requests
from bs4 import BeautifulSoup
import os
import time
import zipfile
from google.colab import files
import re
import json

def get_all_blog_posts():
    """Tüm blog yazılarının linklerini toplar (sayfa sınırı yok)"""
    print("🔍 Blog yazıları aranıyor...")
    
    base_url = "wwebite.com"
    blog_url = "https://wwebite.com/blog/"
    all_links = set()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    page_num = 1
    while True:
        if page_num == 1:
            page_url = blog_url
        else:
            page_url = f"{blog_url}page/{page_num}/"

        print(f"  📄 Sayfa {page_num} kontrol ediliyor...")
        response = requests.get(page_url, headers=headers)
        if response.status_code != 200:
            print(f"    ⏭️ Sayfa {page_num} bulunamadı, durduruluyor")
            break
        
        soup = BeautifulSoup(response.content, 'html.parser')
        page_links = set()

        for link in soup.find_all('a', href=True):
            href = link.get('href')
            if href.startswith('/'):
                full_url = base_url + href
            elif href.startswith('http') and 'webdanismanlik.com.tr' in href:
                full_url = href
            else:
                continue
            
            if (full_url not in all_links and
                full_url != blog_url and 
                full_url != base_url and
                'webdanismanlik.com.tr' in full_url and
                not any(exclude in full_url for exclude in [
                    '/kategori/', '/tag/', '/page/', '/wp-', '/feed',
                    'author', 'archive', '/blog/$', '/blog#'
                ])):
                page_links.add(full_url)
        
        if not page_links:
            print(f"    ⏭️ Sayfa {page_num}'da yeni link bulunamadı")
            break
        
        all_links.update(page_links)
        print(f"    ✅ Sayfa {page_num}: {len(page_links)} yeni link")
        
        page_num += 1
        time.sleep(1)
    
    return list(all_links)

def extract_article_content(url, headers):
    """Bir blog yazısının içeriğini çıkarır + resim linkleri"""
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        article_data = {
            'url': url,
            'title': '',
            'content': '',
            'date': '',
            'author': '',
            'excerpt': '',
            'images': []   # 🔥 yeni eklendi
        }
        
        # Başlık
        title_selectors = [
            'h1.entry-title',
            'h1.post-title', 
            '.entry-header h1',
            '.post-header h1',
            'h1',
            '.title h1',
            '.article-title'
        ]
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem and title_elem.get_text().strip():
                article_data['title'] = title_elem.get_text().strip()
                break
        if not article_data['title']:
            page_title = soup.find('title')
            if page_title:
                title = page_title.get_text().strip()
                title = title.replace(' – web Danışmanlık', '').replace(' | web Danışmanlık', '')
                article_data['title'] = title
        
        # İçerik
        content_selectors = [
            '.entry-content',
            '.post-content',
            '.article-content',
            'article .content',
            '.single-post-content',
            '.post-body',
            'main article'
        ]
        content_found = False
        content_elem = None
        for selector in content_selectors:
            elem = soup.select_one(selector)
            if elem:
                content_elem = elem
                for tag in elem(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe', 'noscript']):
                    tag.decompose()
                content = elem.get_text(separator='\n').strip()
                if len(content) > 100:
                    article_data['content'] = content
                    content_found = True
                    break
        if not content_found:
            for tag in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe', 'noscript']):
                tag.decompose()
            main_selectors = ['main', 'article', '.main', '.content', '#content']
            for selector in main_selectors:
                elem = soup.select_one(selector)
                if elem:
                    content_elem = elem
                    content = elem.get_text(separator='\n').strip()
                    if len(content) > 200:
                        article_data['content'] = content
                        break
        
        # Resimler 🔥
        if content_elem:
            imgs = content_elem.find_all('img')
            for img in imgs:
                if img.get('src'):
                    article_data['images'].append(img['src'])
        
        # Tarih
        date_selectors = ['time[datetime]', '.entry-date', '.post-date', '.published', '.date']
        for selector in date_selectors:
            date_elem = soup.select_one(selector)
            if date_elem:
                date_text = date_elem.get('datetime') or date_elem.get_text().strip()
                if date_text:
                    article_data['date'] = date_text
                    break
        
        # Yazar
        author_selectors = ['.author .name', '.post-author', '.entry-author', '.by-author']
        for selector in author_selectors:
            author_elem = soup.select_one(selector)
            if author_elem:
                article_data['author'] = author_elem.get_text().strip()
                break
        
        # Özet
        if article_data['content']:
            paragraphs = article_data['content'].split('\n')
            for p in paragraphs:
                p = p.strip()
                if len(p) > 50:
                    article_data['excerpt'] = p[:200] + '...' if len(p) > 200 else p
                    break
        
        return article_data
        
    except Exception as e:
        print(f"  ❌ İçerik çıkarma hatası: {e}")
        return None

 

def scrape_all_web_articles():
    """Ana scraping fonksiyonu"""
    print("🚀 web Danışmanlık Blog Scraper v2.0")
    
    if not os.path.exists("web_blog_articles"):
        os.makedirs("web_blog_articles")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    all_links = get_all_blog_posts()
    if not all_links:
        print("❌ Hiç blog yazısı bulunamadı!")
        return
    
    print(f"✅ Toplam {len(all_links)} blog yazısı bulundu!\n")
    
    successful_downloads = 0
    failed_downloads = 0
    all_articles = []
    
    for i, link in enumerate(all_links, 1):
        print(f"📖 İndiriliyor {i}/{len(all_links)}: {link}")
        try:
            article_data = extract_article_content(link, headers)
            if article_data and article_data['title'] and len(article_data['content']) > 100:
                safe_title = re.sub(r'[^\w\s-]', '', article_data['title'])
                safe_title = re.sub(r'[-\s]+', '-', safe_title)
                safe_title = safe_title[:80]
                
                filename = f"web_blog_articles/{i:03d}_{safe_title}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(f"Başlık: {article_data['title']}\n")
                    f.write(f"URL: {article_data['url']}\n")
                    f.write(f"Tarih: {article_data['date']}\n")
                    f.write(f"Yazar: {article_data['author']}\n")
                    f.write(f"Özet: {article_data['excerpt']}\n")
                    f.write(f"İçerik Uzunluğu: {len(article_data['content'])} karakter\n")
                    f.write(f"İndirilme: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write("=" * 80 + "\n\n")
                    f.write(article_data['content'])
                
                json_filename = f"web_blog_articles/{i:03d}_{safe_title}.json"
                with open(json_filename, 'w', encoding='utf-8') as f:
                    json.dump(article_data, f, ensure_ascii=False, indent=2)
                
                all_articles.append(article_data)
                successful_downloads += 1
                print(f"  ✅ Kaydedildi: {article_data['title']} ({len(article_data['content'])} karakter)")
            else:
                failed_downloads += 1
                print("  ❌ İçerik alınamadı veya boş")
        
        except Exception as e:
            failed_downloads += 1
            print(f"  ❌ Genel hata: {str(e)[:100]}...")
        
        time.sleep(1)
    
    summary = {
        'toplam_link': len(all_links),
        'basarili_indirme': successful_downloads,
        'basarisiz_indirme': failed_downloads,
        'tarih': time.strftime('%Y-%m-%d %H:%M:%S'),
        'makaleler': [{'baslik': a['title'], 'url': a['url'], 'uzunluk': len(a['content'])} for a in all_articles]
    }
    
    with open('web_blog_articles/ozet_rapor.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    if successful_downloads > 0:
        print(f"\n🎉 Scraping tamamlandı! ✅ {successful_downloads} başarılı, ❌ {failed_downloads} başarısız")
        
        zip_filename = "web_blog_makaleleri.zip"
        with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, filenames in os.walk("web_blog_articles"):
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    arcname = os.path.relpath(file_path, "web_blog_articles")
                    zipf.write(file_path, arcname)
        
        print(f"✅ ZIP hazır: {zip_filename}")
        try:
            files.download(zip_filename)
        except:
            print("⚠️ Otomatik indirme başarısız. Manuel indirmek için çalıştırın: files.download('web_blog_makaleleri.zip')")
    else:
        print("\n❌ Hiç makale indirilemedi!")

# Çalıştır
scrape_all_web_articles()
