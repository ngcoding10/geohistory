#!/usr/bin/env python3
"""Sino-Korean readings of Chinese characters and their Revised Romanization, for names in Korean annals.

    from korean_rr import hanja_rr
    hanja_rr('新羅')   # 'Silla'
    hanja_rr('國內')   # 'Gungnae'

The readings are the Unicode Han Database's kHangul field (Unihan_Readings.txt, Unicode License V3), whose path is
given to load() (tools/cache/unihan/Unihan_Readings.txt by default), or its lines. A character with several readings
takes the one marked as the educational reading (E), unless READING sets another. The romanization follows the Revised
Romanization of Korean (2000) for the sounds of Sino-Korean syllables, whose finals are only k, n, l, m, p and ng: the
initial-sound rule (an initial r drops or becomes n: 李 Yi, 羅 Na), a final carried over to a silent initial (百安
Baegan), and the assimilations across syllables (國內 Gungnae, 新羅 Silla, 百濟 Baekje, 樂浪 Nangnang).
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
_HANGUL = {}
# readings set by hand where the educational one is not the one names use
READING = {'奈': '내', '金': '금', '樂': '락', '句': '구', '麗': '려', '濟': '제', '新': '신', '羅': '라', '靺': '말', '鞨': '갈',
           '倭': '왜', '更': '경', '復': '복', '率': '솔', '北': '북', '宅': '택', '契': '계', '寧': '령', '内': '내', '嵒': '암',
           '祇': '지', '祗': '지', '炤': '소', '照': '소', '昭': '소', '椵': '가', '尒': '이', '厼': '이'}
MISSING = set()

CHO = ['g', 'kk', 'n', 'd', 'tt', 'r', 'm', 'b', 'pp', 's', 'ss', '', 'j', 'jj', 'ch', 'k', 't', 'p', 'h']
JUNG = ['a', 'ae', 'ya', 'yae', 'eo', 'e', 'yeo', 'ye', 'o', 'wa', 'wae', 'oe', 'yo', 'u', 'wo', 'we', 'wi', 'yu',
        'eu', 'ui', 'i']
# finals by index (0 = none); Sino-Korean syllables use only ㄱ ㄴ ㄹ ㅁ ㅂ ㅇ
JONG = ['', 'k', 'kk', 'ks', 'n', 'nj', 'nh', 't', 'l', 'lk', 'lm', 'lb', 'ls', 'lt', 'lp', 'lh', 'm', 'p', 'ps',
        't', 'tt', 'ng', 't', 't', 'k', 't', 'p', 't']
J_K, J_N, J_L, J_M, J_P, J_NG = 1, 4, 8, 16, 17, 21
I_G, I_N, I_D, I_R, I_M, I_B, I_S, I_O, I_J, I_H = 0, 2, 3, 5, 6, 7, 9, 11, 12, 18


def load(path=None, lines=None):
    """Reads the kHangul readings from Unihan_Readings.txt (its path, or its lines)."""
    if lines is None:
        path = path or os.path.join(HERE, 'cache', 'unihan', 'Unihan_Readings.txt')
        with open(path, encoding='utf-8') as fh:
            lines = fh.read().splitlines()
    for line in lines:
        if '\tkHangul\t' not in line:
            continue
        cp, _, val = line.rstrip('\n').split('\t')
        ch = chr(int(cp[2:], 16))
        rs = [x.split(':') for x in val.split()]
        best = next((r for r, f in rs if 'E' in f), rs[0][0])
        _HANGUL[ch] = best


def syllables(text):
    """[(initial, vowel, final) indexes] of the Hangul reading of a run of characters; None for one without."""
    out = []
    for ch in text:
        h = READING.get(ch) or _HANGUL.get(ch)
        if not h:
            out.append(None)
            continue
        c = ord(h[0]) - 0xAC00
        out.append((c // 588, (c % 588) // 28, c % 28))
    return out


def initial_rule(s):
    """The initial-sound rule of South Korean: 리 → 이, 라 → 나, 녀 → 여 at the start of a word."""
    i, v, f = s
    yi = JUNG[v] in ('i', 'ya', 'yae', 'yeo', 'ye', 'yo', 'yu')
    if i == I_R:
        return (I_O if yi else I_N, v, f)
    if i == I_N and yi:
        return (I_O, v, f)
    return s


def rr(syls):
    """The Revised Romanization of a word given as syllables."""
    if not syls:
        return ''
    syls = [initial_rule(syls[0])] + list(syls[1:])
    # 렬 and 률 are read 열 and 율 after a vowel or ㄴ (武烈 Muyeol, 陳列 jinyeol)
    syls = [(I_O, v, f) if k and i == I_R and JUNG[v] in ('yeo', 'yu') and JONG[f] == 'l' and
            JONG[syls[k - 1][2]] in ('', 'n') else (i, v, f) for k, (i, v, f) in enumerate(syls)]
    out = ''
    for k, (i, v, f) in enumerate(syls):
        nxt = syls[k + 1] if k + 1 < len(syls) else None
        prev_f = syls[k - 1][2] if k else 0
        # the initial, after the final of the syllable before
        if k and prev_f and i == I_O and JONG[prev_f] != 'ng':
            ini = ''                        # the final before was carried over
        elif k and i == I_R:
            ini = 'l' if JONG[prev_f] == 'l' else ('n' if JONG[prev_f] in ('k', 'n', 'm', 'p', 'ng') else 'r')
            if JONG[prev_f] == 'n':
                ini = 'l'                   # 신라 Silla
        elif k and i == I_N and JONG[prev_f] == 'l':
            ini = 'l'                       # 설날 Seollal
        else:
            ini = CHO[i]
        # the final, before the initial of the next syllable
        fin = JONG[f]
        if nxt:
            ni = nxt[0]
            if fin and ni == I_O and fin != 'ng':
                fin = {'k': 'g', 'p': 'b', 'l': 'r', 't': 's'}.get(fin, fin) if fin != 'n' and fin != 'm' else fin
            elif fin == 'k' and ni in (I_N, I_M, I_R):
                fin = 'ng'
            elif fin == 'p' and ni in (I_N, I_M, I_R):
                fin = 'm'
            elif fin == 'n' and ni == I_R:
                fin = 'l'
        out += ini + JUNG[v] + fin
    return out


def hanja_rr(text, cap=True):
    """The romanization of a name in Chinese characters; '' when one of its characters has no reading (kept in
    MISSING)."""
    syls = syllables(text)
    if not syls or None in syls:
        MISSING.update(ch for ch, s in zip(text, syls) if s is None)
        return ''
    r = rr(syls)
    return r[:1].upper() + r[1:] if cap else r


if __name__ == '__main__':
    import sys
    load(sys.argv[1] if len(sys.argv) > 1 else None)
    for t in ['新羅', '百濟', '高句麗', '國內', '樂浪', '奈勿', '實聖', '訥祇', '金城', '明活', '獨山', '吐含', '悉直',
              '何瑟羅', '平壤', '熊津', '泗沘', '漢城', '靺鞨', '倭', '慶州', '李', '羅州', '百安', '法興', '眞興',
              '居柒夫', '金庾信', '黃山', '帶方', '契丹', '渤海', '弓裔', '甄萱', '王建', '溫祚', '近肖古']:
        print(t, hanja_rr(t))
