#!/usr/bin/env python3
"""Build the VB-MAPP Stimulus Kit picture bank from the "All Language pictures" Dropbox folder.

Usage: python3 build_bank.py <raw_dir> <out_dir> [labels_override.json]

raw_dir  : unzipped "All Language pictures" folder (topic folders inside)
out_dir  : the app repo; writes bank/<topic>/<nnn>.jpg and bank/bank.json
labels_override.json : {"<topic>/<relative path>": "label" | null}  (null = leave out)

Each photo is resized to fit 640 px, white-flattened, EXIF-rotated, saved as progressive JPEG q74.
"""
import json, os, re, sys, unicodedata
from PIL import Image, ImageOps

RAW, OUT = sys.argv[1], sys.argv[2]
OVR = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
MAX = 640
# Source photos that are sideways with no EXIF orientation (12 at the right): rotate 90 deg counter-clockwise.
ROTATE = {'telling time/DSC_0334.jpg', 'telling time/DSC_0346.jpg', 'telling time/DSC_0366.jpg', 'telling time/DSC_0367.jpg', 'telling time/DSC_0382.jpg'}

# Topic folder -> (slug, display name, kind)
# kind: noun (tact/listener/match), pair (grouped by leading number), seq (sequencing), text (letters/numbers/words)
TOPICS = {
    'actions': ('actions', 'Actions', 'noun'),
    'alphabet': ('alphabet', 'Alphabet', 'text'),
    'amusement park and fair': ('fair', 'Amusement park & fair', 'noun'),
    'animals': ('animals', 'Animals', 'noun'),
    'associations': ('associations', 'Associations (go-togethers)', 'pair'),
    'baby and toddler items': ('baby', 'Baby & toddler items', 'noun'),
    'block structures': ('blocks', 'Block structures', 'noun'),
    'body parts': ('body', 'Body parts', 'noun'),
    'categories and non identical matching': ('categories', 'Categories & non-identical matching', 'noun'),
    'clothes': ('clothes', 'Clothes', 'noun'),
    'coins, counting, adding': ('coins', 'Coins, counting & adding', 'text'),
    'color and shape discriminations and patterns': ('colorshape', 'Color & shape discriminations, patterns', 'noun'),
    'colors': ('colors', 'Colors', 'noun'),
    'descriptions': ('descriptions', 'Descriptions (adjectives)', 'noun'),
    'emotions': ('emotions', 'Emotions', 'noun'),
    'everyday labels': ('everyday', 'Everyday labels', 'noun'),
    'food': ('food', 'Food', 'noun'),
    'furniture appliances': ('furniture', 'Furniture & appliances', 'noun'),
    'nature': ('nature', 'Nature', 'noun'),
    'numbers and counting': ('numbers', 'Numbers & counting', 'text'),
    'opposites': ('opposites', 'Opposites', 'pair'),
    'play things': ('play', 'Play things', 'noun'),
    'prepositions': ('prepositions', 'Prepositions', 'noun'),
    'same and different with shapes': ('samediff', 'Same & different (shapes)', 'noun'),
    'school office and art supples': ('school', 'School, office & art supplies', 'noun'),
    'sequencing': ('sequencing', 'Sequencing', 'seq'),
    'shapes': ('shapes', 'Shapes', 'noun'),
    'sight words': ('sightwords', 'Sight words', 'text'),
    'telling time': ('time', 'Telling time', 'noun'),
    'vehicles': ('vehicles', 'Vehicles', 'noun'),
    'weather': ('weather', 'Weather', 'noun'),
}

TYPO = {
    'farris': 'ferris', 'rollar': 'roller', 'rolar': 'roller', 'carmival': 'carnival', 'aligator': 'alligator',
    'brocoli': 'broccoli', 'couliflower': 'cauliflower', 'cofee': 'coffee', 'escalater': 'escalator',
    'falled': 'fallen', 'handkercheif': 'handkerchief', 'bicycly': 'bicycle', 'bycycle': 'bicycle',
    'baloons': 'balloons', 'chocalate': 'chocolate', 'chile': 'chili', 'oennies': 'pennies', 'nickle': 'nickel',
    'nickles': 'nickels', 'suprised': 'surprised', 'heppy': 'happy', 'retangle': 'rectangle', 'diferent': 'different',
    'emnu': 'emu', 'kaki': 'khaki', 'jamas': 'pajamas', 'passy': 'pacifier', 'dumster': 'dumpster',
    'balll': 'ball', 'ballll': 'ball', 'balllll': 'ball', 'ballx': 'ball', 'ballz': 'ball', 'hattt': 'hat',
    'bibb': 'bib', 'bookk': 'book', 'bathtubb': 'bathtub', 'facegoat': 'goat', 'billygoat': 'billy goat',
    'infront': 'in front', 'ballleft': 'ball left', 'ballon': 'ball on', 'beachocean': 'beach', 'oceanbeach': 'ocean',
    'mrpotatohead': 'Mr. Potato Head', 'mrspotatohead': 'Mrs. Potato Head', 'potatohead': 'potato head',
    'dumptruck': 'dump truck', 'penpaper': 'pen and paper', 'playdoh': 'play-doh', 'uv': 'SUV',
    'darkoff': 'dark (off)', 'lighton': 'light (on)', 'rightside': 'right side',
}


# Whole-label fixes applied after cleaning (filename typos, run-together words, clearer tact answers).
FINAL = {
    'bookk': 'book', 'cupp': 'cup', 'hatt': 'hat', 'hatz': 'hat', 'elephan': 'elephant', 'dogg': 'dog', 'gorillaa': 'gorilla',
    'fann': 'fan', 'sinkk': 'sink', 'lipstickk': 'lipstick', 'hermonica': 'harmonica', 'hermonicaa': 'harmonica',
    'toilete paper': 'toilet paper', 'tpaste': 'toothpaste', 'spatchula': 'spatula', 'x box player': 'Xbox', 'q tip': 'Q-tip',
    'Q-tips': 'Q-tips', 'door knob': 'doorknob', 'sun glasses': 'sunglasses', 'infant carseat': 'infant car seat',
    'racoonn': 'raccoon', 'rino': 'rhino', 'rino face': 'rhino', 'squirel': 'squirrel', 'lama': 'llama', 'caterpiller': 'caterpillar',
    'toy octupus': 'toy octopus', 'hippo2 puppet': 'hippo puppet', 'mousey puppet': 'mouse puppet', 'camel face': 'camel',
    'tiger head': 'tiger', 'big elephant': 'elephant', 'hippo mouth open': 'hippo', 'panda walking': 'panda',
    'polar bear standing': 'polar bear', 'peacock open': 'peacock', 'duck swimming': 'duck', 'dog chewing': 'dog',
    'lots of cows': 'cows', '3 giraffe': 'giraffes', '3horses': 'horses', 'japenese chicken': 'chicken',
    'shoes tap': 'tap shoes', 'moreflowers': 'flowers', 'more flowers': 'flowers', 'winterhat': 'winter hat',
    'childs jacket': "child's jacket", 'girls shirt': "girl's shirt", 'goldfishcrackers': 'goldfish crackers',
    'maccheese': 'mac and cheese', 'mandms': 'M&Ms', 'pepers': 'peppers', 'pinapple': 'pineapple', 'pizzaslice': 'pizza slice',
    'potatos': 'potatoes', 'fried potatos': 'fried potatoes', 'tomatos': 'tomatoes', 'raisens': 'raisins', 'sandwhich': 'sandwich',
    'sliced arange': 'sliced orange', 'babyfood': 'baby food', 'weepen willow tree': 'weeping willow tree', 'pompas grass': 'pampas grass',
    'tramploine': 'trampoline', 'xylaphone': 'xylophone', 'elmers glue': "Elmer's glue", 'elmo': 'Elmo', 'curious george': 'Curious George',
    'winnie the pooh': 'Winnie the Pooh', 'lincoln logs': 'Lincoln Logs', 'schoolbus': 'school bus', 'see and say': "See 'n Say",
    'hocky player': 'playing hockey', 'fireman putting out fire': 'putting out a fire', 'cutting his hair': 'cutting hair',
    'different ferris wheel': 'ferris wheel', 'kid roller coaster': 'roller coaster', 'horse merry go round': 'merry-go-round',
    'merry go round': 'merry-go-round', 'ski ball': 'skee-ball', 'firetruck': 'fire truck', 'firetruck with ladder': 'fire truck with ladder',
    'shuttle': 'space shuttle', 'mouthorlips': 'lips', 'mouthorteeth': 'teeth', 'mouthortoungueorteeth': 'tongue',
    'stomach belly': 'belly', 'hair head back': 'back of head', 'watchonwrist': 'watch on wrist', 'VHSother': 'VHS tape',
    'VHS': 'VHS tape', 'DVD playeropen': 'open DVD player', 'shapesorter': 'shape sorter', 'pen and paper write': 'writing with a pen',
    'xylophone': 'xylophone', 'spaghetti pan': 'spaghetti', 'spaghetti plate': 'spaghetti', 'baby wash w lotion': 'baby wash and lotion',
    'back pack': 'backpack', 'bar climb': 'climbing bars', 'barn farm': 'toy farm', 'soccer pillow': 'soccer ball pillow',
    'rubber duck': 'rubber duck', 'stuffed bear': 'teddy bear', 'beachocean': 'beach', 'sweet gum': 'sweet gum ball',
    '5 cents 25 cents': '5 nickels 25 cents', 'cheesestick': 'cheese stick', 'chili dip': 'chili dip', 'lettuce head': 'lettuce', 'onion bulbs': 'onions',
}
GROUP_LABELS = {('associations', 15, 'both'): 'toothbrush and toothpaste'}


def finalize(topic, label, group):
    s = re.sub(r'([a-z])\1{2,}$', r'\1', label)          # bookkkk -> book, hattttt -> hat
    if topic in ('sight words', 'coins, counting, adding'):
        s = re.sub(r'(?<=[A-Za-z])\d+$', '', s)               # Yellow1 -> Yellow
        s = re.sub(r' total \d+$', ' total', s)               # "15 cents total 2"
    s = FINAL.get(s, FINAL.get(s.lower(), s))
    s = GROUP_LABELS.get((topic, group, s), s)
    return s

PRON = re.compile(r'^(he|she|they|it|baby|the baby)\s+(is|are)\s+', re.I)
EMO = ['angry', 'happy', 'sad', 'scared', 'surprised', 'sleepy', 'disappointed']


def nfc(s):
    return unicodedata.normalize('NFC', s)


def fix_words(s):
    out = []
    for w in s.split(' '):
        lw = w.lower()
        out.append(TYPO.get(lw, w))
    return ' '.join(out)


def base_name(fn):
    s = re.sub(r'\.(jpe?g)$', '', fn, flags=re.I)
    s = s.replace('_', ' ').strip(' .')
    return re.sub(r'\s+', ' ', s)


def clean_label(topic, sub, fn):
    """Return (label, group, step) for a file. group: pairing id (pair topics), step: sequence order."""
    s = base_name(fn)
    group = step = None
    kind = TOPICS[topic][2]
    if kind == 'pair':
        m = re.match(r'^(\d+)\s*(.*)$', s)
        if m:
            group, s = int(m.group(1)), m.group(2)
    if kind == 'seq':
        m = re.match(r'^(\d+)\s*(.*)$', s) or None
        if m:
            step, s = int(m.group(1)), m.group(2)
        else:
            m = re.match(r'^(.*?)\s*(\d+)$', s)
            if m:
                s, step = m.group(1), int(m.group(2))
        group = s.lower().strip()
    if kind == 'text':
        return fix_words(s), None, None
    if topic == 'prepositions':
        s = re.sub(r'^0', '', s)
    if topic == 'emotions':
        s = re.sub('heppy', 'happy', s, flags=re.I)
        s = re.sub('suprised', 'surprised', s, flags=re.I)
        low = s.lower()
        if low.startswith('o') and any(low[1:].startswith(e) for e in EMO + ['surprised']):
            s = s[1:]
        s = re.sub(r'DSC\s*\d+$', '', s).strip()
    s = PRON.sub('', s)
    if kind not in ('text',):
        # trailing variant numbers: "apples2", "hand3", "helicopter 43", "ball 2"
        s = re.sub(r'\s*\d+$', '', s).strip()
    s = fix_words(s)
    if topic == 'emotions':
        for e in EMO:
            if e in s.lower():
                s = e
                break
    if s and s.isupper() is False and s[0].isupper() and not (len(s) > 1 and s[1].isupper()) and not s.startswith(('Mr', 'US', 'SUV', 'CD', 'DVD', 'VCR', 'VHS', 'Bible', 'Elmo', 'Q-')):
        s = s[0].lower() + s[1:]
    return s.strip(), group, step


def main():
    topics_out = []
    items = []
    used = {}
    for tdir in sorted(os.listdir(RAW)):
        tp = os.path.join(RAW, tdir)
        if not os.path.isdir(tp):
            continue
        key = nfc(tdir).lower()
        if key not in TOPICS:
            print('skip folder', tdir)
            continue
        slug, name, kind = TOPICS[key]
        os.makedirs(os.path.join(OUT, 'bank', slug), exist_ok=True)
        n = 0
        for root, dirs, files in os.walk(tp):
            dirs.sort()
            for fn in sorted(files, key=lambda x: x.lower()):
                if not re.search(r'\.jpe?g$', fn, re.I):
                    continue
                rel = os.path.relpath(os.path.join(root, fn), tp)
                sub = os.path.dirname(rel)
                okey = f'{key}/{nfc(rel)}'
                label, group, step = clean_label(key, sub, fn)
                osub = None
                if okey in OVR:
                    if OVR[okey] is None:
                        continue
                    if isinstance(OVR[okey], dict):
                        label, osub = OVR[okey]['l'], OVR[okey].get('s')
                    else:
                        label = OVR[okey]
                if okey not in OVR:
                    label = finalize(key, label, group)
                if not label or re.match(r'^DSC\b', label, re.I):
                    print('UNLABELED', okey)
                    continue
                n += 1
                out_rel = f'bank/{slug}/{n:03d}.jpg'
                try:
                    im = Image.open(os.path.join(root, fn))
                    im = ImageOps.exif_transpose(im)
                    if im.mode in ('RGBA', 'LA', 'P'):
                        im = im.convert('RGBA')
                        bg = Image.new('RGB', im.size, (255, 255, 255))
                        bg.paste(im, mask=im.split()[-1])
                        im = bg
                    else:
                        im = im.convert('RGB')
                    if okey in ROTATE:
                        im = im.rotate(90, expand=True)
                    im.thumbnail((MAX, MAX), Image.LANCZOS)
                    im.save(os.path.join(OUT, out_rel), 'JPEG', quality=74, optimize=True, progressive=True)
                except Exception as e:
                    print('FAILED', okey, e)
                    n -= 1
                    continue
                it = {'t': slug, 'f': out_rel, 'l': label, 'w': im.width, 'h': im.height}
                if osub:
                    it['s'] = osub
                elif sub:
                    it['s'] = fix_words(re.sub(r'\s+', ' ', nfc(sub).replace('/', ' · ')).strip())
                if group is not None:
                    it['g'] = group
                if step is not None:
                    it['n'] = step
                items.append(it)
        topics_out.append({'id': slug, 'name': name, 'kind': kind, 'count': n})
    topics_out = [t for t in topics_out if t['count']]
    topics_out.sort(key=lambda t: t['name'].lower())
    size = sum(os.path.getsize(os.path.join(OUT, i['f'])) for i in items)
    json.dump({'version': 1, 'source': 'Dropbox /Josh Pritchard/All Language pictures', 'bytes': size,
               'topics': topics_out, 'items': items},
              open(os.path.join(OUT, 'bank', 'bank.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(items)} photos, {size/1e6:.1f} MB, {len(topics_out)} topics')


if __name__ == '__main__':
    main()
