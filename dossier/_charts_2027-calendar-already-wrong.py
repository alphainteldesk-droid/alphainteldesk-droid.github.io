"""The three dates that moved (Dossier No. 9, Jan 2, 2027). Plain HTML so it stays readable on phones. Writes {"moved": html} to the path given."""
import json, sys
R = [("Trade truce ends", "Jan 10", "Jul 10", "Changed Dec 23"), ("France votes", "Apr 18", "Apr 11", "Changed Dec 23"), ("Last Fed decision", "Dec 8", "Nov 17", "Changed Nov 12")]
css = ('<style>.mvd{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:4px 28px;align-items:center;padding:12px 0}.mvd+.mvd{border-top:1px solid var(--line)}.mvd b{display:block;font-size:20px;line-height:1.25}'
       '.mvd small{display:block;font-size:15px;color:#a6b4c6}.mvd s{font-size:22px;color:#a6b4c6;text-decoration:line-through 2px #ff8f8f}.mvd strong{font-size:32px;line-height:1.1;color:#2cc7f2;min-width:112px;text-align:right}'
       '@media(max-width:560px){.mvd{grid-template-columns:minmax(0,1fr) auto;gap:0 12px}.mvd>span{grid-row:1/3}.mvd b{font-size:17px}.mvd s{font-size:16px;text-align:right}.mvd strong{font-size:25px;min-width:0}}</style>')
h = css + "".join('<div class="mvd"><span><b>%s</b><small>%s</small></span><s aria-label="was %s">%s</s><strong>%s</strong></div>' % (n, c, a, a, b) for n, a, b, c in R)
json.dump({"moved": h}, open(sys.argv[1], "w"))
