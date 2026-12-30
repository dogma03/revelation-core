.pragma library

// The same cell painter drives the desktop cards and the editor in Control.
const {sin, cos, sqrt, floor, round, min, max, abs} = Math
const tau = Math.PI * 2
function wrap(x, n) { return (x % n + n) % n }
function noise(i) { return wrap(sin(i * 94.13 + 3.17) * 43758.55, 1) }

function grid(width, height) {
    const glyph = new Array(width * height)
    const tone = new Uint8Array(width * height)
    function put(x, y, ch, ink) {
        x = round(x)
        y = round(y)
        if (x < 0 || y < 0 || x >= width || y >= height) return
        const i = y * width + x
        glyph[i] = ch
        tone[i] = ink
    }
    function write(x, y, text, ink) {
        for (let i = 0; i < text.length; ++i) put(x+i, y, text[i], ink)
    }
    // Batch a row by tone instead of laying out every glyph separately. The
    // small horizontal scale keeps the monospace advance equal to one cell.
    const padding = " ".repeat(width)
    function draw(ctx, w, h, colors) {
        const cw = w / width, ch = h / height
        const advance = ctx.measureText("MMMMMMMM").width / 8 || cw
        const rows = ["","","","",""], offsets = [0,0,0,0,0]
        ctx.save()
        ctx.scale(cw/advance,1)
        ctx.textAlign = "left"
        for (let y = 0; y < height; ++y) {
            for (let x = 0; x < width; ++x) {
                const i = y*width+x, c = glyph[i]
                if (!c || c === " ") continue
                const k = tone[i]
                if (!rows[k]) offsets[k] = x
                else rows[k] += padding.slice(0, x-offsets[k]-rows[k].length)
                rows[k] += c
            }
            for (let k = 1; k < rows.length; ++k) {
                if (!rows[k]) continue
                ctx.fillStyle = colors[k]
                ctx.fillText(rows[k], offsets[k]*advance, (y+0.5)*ch)
                rows[k] = ""
            }
        }
        ctx.restore()
    }
    return {w:width, h:height, cx:(width-1)/2, cy:(height-1)/2, put, write, draw,
            clear:() => glyph.fill(""), glyph, tone}
}

function symbol(ramp, level) {
    return ramp[round(max(0, min(1, level))*(ramp.length-1))]
}

function spectrum(g, t, ramp, levels) {
    const bands = levels.length
    for (let x = 0; x < g.w; ++x) {
        const u = x/(g.w-1) * max(0, bands-1)
        const low = floor(u), mix = u-low
        const a = levels[low] || 0, b = levels[low+1] ?? a
        const amplitude = (a + (b-a)*mix)/8
        const height = amplitude * g.cy
        const wave = g.cy + height * sin(u*0.82-t*4)
        for (let y = 0; y < g.h; ++y) {
            const d = abs(y-g.cy)
            if (d <= height) {
                const value = 0.12 + 0.65 * (1-d/(height+0.5))
                g.put(x, y, symbol(ramp, value), d >= height-0.7 ? 2 : 1)
            }
        }
        g.put(x, wave, amplitude > 0.05 ? symbol(ramp, amplitude) : "─", amplitude > 0.05 ? 4 : 1)
    }
}

// Coarse original coastlines in longitude/latitude. Rasterize only on first use.
const regions = [
    [-168,67,-148,71,-126,69,-96,73,-78,61,-62,56,-52,48,-70,44,-81,31,-81,25,
     -93,29,-94,20,-80,8,-86,9,-106,22,-117,33,-125,50,-141,60,-164,56],
    [-81,9,-67,12,-48,1,-35,-6,-42,-22,-53,-32,-68,-55,-75,-49,-72,-20,-81,-5],
    [-72,81,-25,83,-17,69,-43,59,-56,65],
    [-17,35,10,37,34,31,43,13,51,11,41,-4,35,-23,21,-35,14,-31,9,-7,
     9,4,-9,5,-18,17],
    [-10,36,-9,44,4,48,10,54,7,60,18,70,33,68,40,57,60,70,98,77,142,70,
     175,66,169,58,150,57,154,47,137,54,124,42,120,25,108,20,104,4,
     97,17,86,22,77,7,67,25,56,26,43,14,35,31,25,37,19,42,14,38,8,43],
    [112,-22,123,-15,136,-11,141,-17,146,-11,154,-27,148,-38,134,-33,
     114,-35],
    [93,5,114,7,131,-2,147,-5,141,-9,125,-6,105,-8],
    [130,32,141,44,145,42,138,33],
    [-8,50,-6,59,1,56,2,51],
    [46,-13,50,-14,47,-26,43,-22],
    [166,-45,177,-37,175,-42,168,-47]
]
let atlas
function landMap() {
    if (atlas) return atlas
    atlas = new Uint8Array(180*90)
    for (let row = 0; row < 90; ++row) {
        const lat = 89 - 2*row
        for (const coast of regions) {
            const edges = []
            for (let i = 0, j = coast.length-2; i < coast.length; j = i, i += 2) {
                const a = coast[i+1], b = coast[j+1]
                if ((a > lat) !== (b > lat))
                    edges.push((180 + coast[i] + (lat-a)*(coast[j]-coast[i])/(b-a))/2)
            }
            edges.sort((x,y) => x-y)
            for (let k = 0; k+1 < edges.length; k += 2)
                atlas.fill(1, row*180 + round(edges[k]), row*180 + round(edges[k+1]))
        }
    }
    return atlas
}

function planet(g, t, ramp) {
    const land = landMap()
    const r = min(g.cy, (g.cx-1)/1.65)
    for (let i = 0; i < 32; ++i)
        g.put(noise(i)*g.w, noise(84+i)*g.h, sin(t*1.3+i*8)>0.94 ? "+" : "·", 1)
    for (let j = 0; j < g.h; ++j) {
        for (let i = 0; i < g.w; ++i) {
            const x = (i-g.cx)/(r*1.65), y = (g.cy-j)/r
            const d = x*x + y*y
            if (d > 1) continue
            const z = sqrt(1-d)
            const lat = Math.asin(y*0.98+z*0.17)
            const lon = Math.atan2(x, z*0.98-y*0.17) + t*0.28 + 0.32
            const row = min(89, floor((0.5-lat/Math.PI)*90))
            const col = floor(wrap(0.5+lon/tau,1)*180)
            const solid = land[row*180+col] || row > 80 || row < 4
            const sun = max(0, -0.68*x + 0.35*y + 0.65*z)
            // Keep an outline on the night side even with a dark wallpaper.
            const rim = d > 0.77
            const ink = solid ? 0.49+0.51*sun : (rim ? 0.33 : 0.08)+0.22*sun
            const tone = solid ? (sun>0.79 ? 4 : sun>0.2 ? 3 : 2) : (rim ? 2 : 1)
            g.put(i,j,symbol(ramp,ink),tone)
        }
    }
    const phase = t*0.62
    const mx = g.cx + (g.cx-2)*cos(phase), my = g.cy + r*0.54*sin(phase)
    if (sin(phase) > 0 || abs(mx-g.cx)>r*1.65+1) g.write(mx-1,my,"(●)",4)
}

function aquarium(g, t, ramp) {
    for (let x = 0; x < g.w; ++x) {
        g.put(x,0, sin(t*1.5 + x*0.55)>0.2 ? "~" : "·",1)
        g.put(x,g.h-1,symbol(ramp, noise(x)*0.57),2)
    }
    for (let i = 0; i < 9; ++i) {
        const x = (i+0.5)*g.w/9
        const y = wrap(i*37 - t*(0.8+noise(i)),g.h-1)
        g.put(x + sin(y*0.7+i),y,y<3 ? "°" : "o",i%3 ? 1 : 2)
        const h = 1 + floor(g.h*0.35*noise(i+19))
        for (let j = 1; j <= h; ++j) {
            const bend = sin(t*1.5 + j*0.75 + i)
            g.put(x + bend*j/h,g.h-1-j, bend>0.2 ? ")" : "(",j===h ? 3 : 2)
        }
    }
    for (let i = 0; i < 4; ++i) {
        const right = i%2 === 0
        const x = wrap(i*0.27*g.w + 9 + (right ? 1 : -1)*t*(2+i*0.7),g.w+9)-8
        const v = 0.24 + i*0.15 + 0.065*sin(t*1.7+i*2)
        const beat = sin(t*5+i) > 0
        const fish = right ? (beat ? "><(((°>" : "»<((°>") : (beat ? "<°)))><" : "<°))>«")
        g.write(x, v*g.h, fish, i%3 ? 3 : 4)
    }
}

function tree(g, t, ramp, uptime) {
    // Logarithmic growth makes the first branches visible within minutes.
    const age = min(1, Math.log1p(max(0,uptime)/60)/Math.log1p(24*60))
    const growth = 1.1 + age*4.9
    function fork(x, y, angle, length, depth, seed) {
        const k = min(1, growth-depth)
        if (k <= 0) return
        const sway = 0.1*depth*sin(t*1.3 + seed*0.7)
        const dx = 1.65*length*sin(angle)*k + sway
        const dy = -length*cos(angle)*k
        const steps = max(1, Math.ceil(max(abs(dx),abs(dy))))
        const stroke = depth===0 ? "║" : abs(dx)<0.5 ? "│"
            : abs(dy)<0.38*abs(dx) ? "─" : dx*dy<0 ? "╱" : "╲"
        for (let j = 0; j < steps; ++j)
            g.put(x + dx*j/steps, y + dy*j/steps, stroke,depth<2 ? 4 : 2)
        const u = x+dx, v = y+dy
        if (depth+1 >= growth) {
            if (age>0.38) {
                g.put(u-1,v,symbol(ramp,0.18+noise(seed)*0.38),2)
                g.put(u+1,v,symbol(ramp,0.23+noise(seed+21)*0.38),2)
                g.put(u,v-1,symbol(ramp,0.35+noise(seed+6)*0.32),3)
            }
            g.put(u,v,symbol(ramp,0.55+noise(seed)*0.45),sin(t+seed)>0.82 ? 4 : 3)
        } else {
            const bend = 0.55 + noise(seed)*0.24
            fork(u,v, angle*0.79-bend,length*0.78,depth+1,seed*2)
            fork(u,v, angle*0.79+bend,length*0.78,depth+1,seed*2+1)
        }
    }
    for (let x = 0; x < g.w; ++x)
        g.put(x,g.h-1,abs(x-g.cx)<5 ? "═" : noise(x)>0.44 ? "─" : "·",1)
    fork(g.cx,g.h-2,0,g.h*0.255,0,1)
    g.write(g.cx-1,g.h-2,"╱│╲",3)
    for (let i = 0; i < 7; ++i) {
        const drift = wrap(noise(i)+t*0.072,1)
        g.put((0.15 + 0.7*noise(i+30))*g.w + sin(t+i)*1.8, drift*(g.h-2),"·",2)
    }
}

function condition(code) {
    if (code === 0) return "clear"
    if (code <= 2) return "partly"
    if (code === 3) return "clouds"
    if (code <= 48) return "fog"
    if (code >= 95) return "storm"
    if ((code>=71 && code<=77) || code===85 || code===86) return "snow"
    return "rain"
}

function weather(g, t, ramp, code, day) {
    const kind = condition(code)
    const sunny = kind === "clear" || kind === "partly"
    const x = sunny && kind==="clear" ? g.cx : g.cx*0.65
    const y = kind === "clear" ? g.cy : g.cy*0.66
    const r = max(1.2, min(g.cy*0.48,g.cx*0.21))
    if (!day)
        for (let i = 0; i < 23; ++i)
            g.put(noise(i)*g.w, noise(i+5)*g.h, sin(t+i*1.7)>0.88 ? "+" : "·",1)
    if (sunny) {
        for (let v = 0; v < g.h; ++v) for (let u = 0; u < g.w; ++u) {
            const d = Math.hypot((u-x)/1.65, v-y)/r
            if (d <= 1 && (day || Math.hypot((u-x-r)/1.65,v-y+0.4*r) > 0.86*r))
                g.put(u,v,symbol(ramp,1-d*0.6),4)
        }
        if (day) for (let i = 0; i < 12; ++i) {
            const a = i*tau/12+t*0.42
            const reach = r*(1.64 + 0.19*sin(t*2+i))
            g.put(x+reach*1.65*cos(a),y+reach*sin(a),"✦",3)
        }
        if (kind==="clear") return
    }
    const cx = g.cx + sin(t*0.68)*g.cx*0.21
    const bottom = round(g.h*0.51)
    for (let i = -2; i <= 2; ++i) {
        const radius = r*(1.35-0.26*abs(i))
        for (let v = 0; v <= radius; ++v) {
            const span = floor(1.52*sqrt(radius*radius-v*v))
            for (let u = -span; u <= span; ++u)
                g.put(cx+i*1.6*r+u,bottom-v,symbol(ramp,0.25+0.68*v/radius),v===0 ? 2 : 4)
        }
    }
    if (kind === "clouds" || kind === "partly") return
    if (kind === "fog") {
        for (let i = 0; i < 3; ++i) g.write(cx-6+sin(i+t)*3,bottom+1+i," ──── ───── ",2)
        return
    }
    for (let i = 0; i < 16; ++i) {
        const snow = kind === "snow"
        const a = wrap(noise(i)+t*(snow ? 0.39 : 1.34),1)
        g.put(cx + (noise(i+19)-0.5)*r*9 + (snow ? sin(t*2+i) : -a*2),
              bottom+1+a*(g.h-bottom-2), snow ? "*" : "╱", i%3 ? 2 : 3)
    }
    if (kind === "storm" && wrap(t,3.1)<0.64) {
        for (let j=0; j<g.h-bottom; ++j) g.put(cx+2-(j%3),bottom+j,"█",4)
    }
}
