#!/usr/bin/env python3
"""Add an Amazon deal to Simon Says Save.

Paste any Amazon product link (from the Amazon app's Share button, Koupon, a
deal site, anything). The ASIN is pulled out of the link and the site always
links it through the sergiosimon-20 tag, whatever tag the pasted link had.
The product photo shows automatically from Amazon's Associates image link;
pass --image only to use a different picture.

Examples:
  python3 scripts/add_deal.py "https://www.amazon.com/dp/B0HB4ZPDF4?tag=someone-20" \
      --title "Baseus PicoGo Pro 100W USB-C Charger" --brand Baseus \
      --category Electronics --price 39.99 --was 59.99 --code 673ZF4ML
  python3 scripts/add_deal.py https://www.amazon.com/dp/B0G3QTHP16 --title "Philips Sonicare 6500" \
      --category Beauty --price 104.99 --was 129.99 --coupon
  python3 scripts/add_deal.py --list          # show what's in the file
  python3 scripts/add_deal.py --remove B0HB4ZPDF4
"""
import argparse, datetime, json, re, sys
from pathlib import Path

FILE = Path(__file__).resolve().parent.parent / 'deals-holiday.json'
TAG = 'sergiosimon-20'
CATS = ['Baby','Beauty','Books','Christmas','Clothing','Drinks','Electronics','Food','Health','Home',
        'Kids','Kitchen','Kitchen Remodel','Pets','Smart Home','Sports','Tools','Travel']

def asin_from(link):
    if re.fullmatch(r'[A-Z0-9]{10}', link.strip().upper()):
        return link.strip().upper()
    m = re.search(r'/(?:dp|gp/product|gp/aw/d|product)/([A-Z0-9]{10})', link, re.I) or re.search(r'[?&]asin=([A-Z0-9]{10})', link, re.I)
    if m:
        return m.group(1).upper()
    if re.search(r'amzn\.(to|com)|a\.co/', link):
        sys.exit('That is a short link. Open it in a browser and paste the full amazon.com/dp/... link instead.')
    sys.exit('Could not find a product code (ASIN) in that link.')

def money(x):
    return f"{float(str(x).replace('$','').replace(',','')):,.2f}"

def load():
    return json.loads(FILE.read_text()) if FILE.exists() else {'updated': None, 'tag': TAG, 'deals': []}

def save(data):
    data['tag'] = TAG
    data['updated'] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).isoformat(timespec='minutes')
    FILE.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('link', nargs='?', help='Amazon product link or ASIN')
    p.add_argument('--title'); p.add_argument('--brand', default='')
    p.add_argument('--category', default='Home', help='One of: ' + ', '.join(CATS))
    p.add_argument('--price', help='Sale price, e.g. 39.99'); p.add_argument('--was', help='Regular price, e.g. 59.99')
    p.add_argument('--code', help='Promo code to enter at checkout')
    p.add_argument('--coupon', action='store_true', help='Deal needs a clip coupon on the Amazon page')
    p.add_argument('--offer', help='Badge text if there is no price, e.g. "Simon\'s pick"')
    p.add_argument('--desc', default='', help='Short description in your own words')
    p.add_argument('--image', help='Optional picture URL or ./file.jpg (default: Amazon product photo)')
    p.add_argument('--ends', help='Date the deal ends, e.g. 2026-12-24 (it hides itself after that)')
    p.add_argument('--pick', action='store_true', help="Mark as one of Simon's top picks")
    p.add_argument('--list', action='store_true'); p.add_argument('--remove', metavar='ASIN')
    a = p.parse_args()
    data = load()

    if a.list:
        for d in data['deals']:
            print(f"{d['asin']}  {d['offer']:<14} {d['title']}  ->  https://www.amazon.com/dp/{d['asin']}?tag={TAG}")
        return
    if a.remove:
        n = len(data['deals']); data['deals'] = [d for d in data['deals'] if d['asin'] != a.remove.upper()]
        save(data); print(f"Removed {n - len(data['deals'])} deal(s)."); return
    if not a.link or not a.title:
        p.error('give an Amazon link and --title')
    if a.category not in CATS:
        p.error(f'--category must be one of: {", ".join(CATS)}')

    asin = asin_from(a.link)
    d = {'asin': asin, 'title': a.title, 'brand': a.brand, 'category': a.category,
         'type': 'code' if a.code else 'coupon' if a.coupon else 'deal', 'code': a.code or None}
    if a.price and a.was:
        now, was = money(a.price), money(a.was)
        d['offer'] = f"{round((1 - float(now.replace(',', '')) / float(was.replace(',', ''))) * 100)}% off"
        extra = ' with code' if a.code else ' after clipping the coupon' if a.coupon else ''
        d['note'] = f"${now} (was ${was}){extra}. Check today's price on Amazon."
    else:
        d['offer'] = a.offer or 'Deal'
        d['note'] = 'Check today\'s price on Amazon.'
    if a.ends: d['ends'] = f'{a.ends}T23:59:00-05:00' if len(a.ends) == 10 else a.ends
    if a.desc: d['desc'] = a.desc
    if a.image: d['image'] = a.image
    if a.pick: d['pick'] = True

    data['deals'] = [x for x in data['deals'] if x['asin'] != asin]
    data['deals'].insert(0, d)
    save(data)
    print(f"Added {asin}: {a.title} ({d['offer']})\n  Link: https://www.amazon.com/dp/{asin}?tag={TAG}")

if __name__ == '__main__':
    main()
