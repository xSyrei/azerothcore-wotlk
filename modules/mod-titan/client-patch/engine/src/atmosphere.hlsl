// Emberforge Engine atmosphere: the whole world's light, haze and colour, drawn over the world once it is done (just
// before the game draws its interface). Nothing here follows the sun or the moon: every pixel is treated alike, so
// the look is the same whichever way the camera turns. Its inputs are the scene as drawn, its distances, and the
// game's own haze colour (set by zone and hour), which also says how far into the night it is (engine.cpp).
//  Bright: at half the screen, the light in the scene: what shines brighter than a threshold (the sky counts less:
//          it is not a lamp). By night the threshold drops, so lamps, torches and windows stand out.
//  Down:   each smaller level (a quarter, an eighth... down to a 32nd), a 13-tap soft average of the one above.
//  Up:     back up, each level plus the smaller one spread over it: light that reaches further the smaller it went.
//  Final:  over the whole screen: night (the dark darker and cooler, what is lit kept), the lights' spill on the
//          ground and walls around them, haze by distance and height in the haze colour with the lights glowing
//          through it, bloom, and a colour grade (day and night tints, saturation, contrast, vignette).
// The experimental lighting (a Game Master's .efex) adds what follows the sun: the sun found on screen (SunCells,
// SunBlocks, SunFind: the brightest sky, eased frame to frame), its shafts through what stands against the sky
// (Shafts), and in Final the light scattered toward it, warm, a vibrance and a filmic curve; and the weather the
// server reports (with the zone's fog, set as the haze by engine.cpp): wet ground and puddles, settled snow, rain's
// streaks, lightning, blowing sand.

sampler2D SceneS : register(s0);      // the world as drawn (Bright, Final)
sampler2D DistanceS : register(s1);   // the eye's distance (view z) in yards, 100000 for the sky
sampler2D LevelS : register(s2);      // Down: the level above; Up: this level's own; Final: the bloom
sampler2D WideS : register(s3);       // Up: the smaller level, spread; Final: the wide light (the spill, the halos)
sampler2D GatherS : register(s4);     // Final: the light the scene's own lamps cast (Gather's output)
sampler2D ShaftS : register(s5);      // Final (experimental): the sun's shafts (Shafts' output)
sampler2D SunS : register(s6);        // Shafts, Final (experimental): the sun on screen (x, y), its strength (z)

// Bright, Down, Up.
float4 Texel : register(c0);          // the source's texel (x, y), threshold, knee
float4 BrightShape : register(c1);    // how much the sky counts, how much light colour is kept (saturation)

// Final.
float4 Night : register(c0);          // how much it is night (0-1), the shade's brightness, keep from, keep to (day
                                      // and night mixed by the engine: the same mood, milder by day)
float4 NightLook : register(c1);      // the shade's loss of colour, its colour (rgb): cool by day, blue by night
float4 Haze : register(c2);           // haze colour (rgb), density (per 100 yards)
float4 HazeShape : register(c3);      // start (yards), height falloff (per yard), most cover, thickest below the eye
float4 Projection : register(c4);     // x scale, y scale, near plane, the camera known (0/1)
float4 ViewX : register(c5);          // the view's rows (world x, y, z), to turn view directions into the world
float4 ViewY : register(c6);
float4 ViewZ : register(c7);
float4 Eye : register(c8);            // the eye in the world, show (0 all, 1 bloom, 2 haze, 3 night, 4 spill,
                                      // 5 point lights, 6 ambient occlusion)
float4 Light : register(c9);          // bloom, spill, halos in the haze, the haze's own light by night
float4 Tint : register(c10);          // the colour grade's tint (rgb, day and night mixed), its amount
float4 Grade : register(c11);         // saturation, contrast, vignette, exposure
float4 Mist : register(c12);          // drifting mist amount, its size (yards), its speed, seconds
float4 Screen : register(c13);        // 1 / width, 1 / height, width / height, highlights' soft shoulder
// Point lights (street lamps, by now only the panel's test light): how many, their strength, their glow in the air.
// Each: where it is in view space (x, y, z) and how far it reaches (yards); its colour.
static const int kLights = 8;
float4 Lights : register(c14);        // count, strength on surfaces, glow in the air, (by day) how much they show
float4 LightAt[kLights * 2] : register(c15);
float4 Shade : register(c31);         // ambient occlusion: strength, radius (yards), how much by night, compare (0/1)
float4 Glow : register(c33);          // the scene's lamps: light on surfaces, (by day) how much they light, on (0/1)
// The experimental lighting (.efex): on (0/1), the shafts' strength, the light scattered toward the sun, vibrance.
float4 Exp : register(c34);
float4 ShaftColour : register(c35);   // the shafts' colour (rgb), the filmic curve's amount
float4 ScatterColour : register(c36); // the sunward light's colour (rgb), how wide it spreads (1: as tuned)
// The experimental weather (engine.cpp UpdateWeather; the haze's share of it is set by Weatherize): how wet the ground
// is, how much snow has settled, the rain's streaks, a lightning flash; puddles' strength, snow falling, sandstorm,
// indoors' lift of the dark.
float4 Wx : register(c37);
float4 WxLook : register(c38);
float4 Split : register(c32);         // by day: warmth of the highlights, coolness of the shadows, daylight's own
                                      // brightening of the air, the light glowing through the haze

static const float3 kLuma = float3(0.2126, 0.7152, 0.0722);
static const float kSky = 50000.0;

float Distance(float2 uv)
{
    return tex2Dlod(DistanceS, float4(uv, 0, 0)).r;
}

float3 Sample(sampler2D s, float2 uv)
{
    return tex2Dlod(s, float4(uv, 0, 0)).rgb;
}

// A 13-tap soft average around uv (the source's texels): wide, and without the flicker of a plain 2x2.
float3 Soft13(sampler2D s, float2 uv, float2 t)
{
    float3 a = Sample(s, uv + t * float2(-2, -2)), b = Sample(s, uv + t * float2(0, -2));
    float3 c = Sample(s, uv + t * float2(2, -2)), d = Sample(s, uv + t * float2(-1, -1));
    float3 e = Sample(s, uv + t * float2(1, -1)), f = Sample(s, uv + t * float2(-2, 0));
    float3 g = Sample(s, uv), h = Sample(s, uv + t * float2(2, 0));
    float3 i = Sample(s, uv + t * float2(-1, 1)), j = Sample(s, uv + t * float2(1, 1));
    float3 k = Sample(s, uv + t * float2(-2, 2)), l = Sample(s, uv + t * float2(0, 2));
    float3 m = Sample(s, uv + t * float2(2, 2));
    return (d + e + i + j) * 0.125 + (a + c + k + m) * 0.03125 + (b + f + h + l) * 0.0625 + g * 0.125;
}

float4 Bright(float2 uv : TEXCOORD0) : COLOR
{
    float3 colour = Soft13(SceneS, uv, Texel.xy);
    float sky = Distance(uv) >= kSky ? BrightShape.x : 1.0;
    // A soft threshold: nothing below threshold - knee, all of it above threshold + knee.
    float l = dot(colour, kLuma);
    float soft = clamp(l - Texel.z + Texel.w, 0.0, 2.0 * Texel.w);
    soft = soft * soft / (4.0 * Texel.w + 1e-4);
    float kept = max(soft, l - Texel.z) / max(l, 1e-4);
    float3 light = colour * kept * sky;
    // The light's colour a little richer (a lamp's glow is warmer than the white of its flame).
    light = lerp(dot(light, kLuma).xxx, light, BrightShape.y);
    // Eased with last frame's (BrightShape.z: how much of this frame's is taken; 1 when there is none): a spark
    // or a glow moving by a pixel no longer makes its bloom, spill and halos jump frame to frame.
    float3 last = tex2Dlod(LevelS, float4(uv, 0, 0)).rgb;
    return float4(lerp(last, light, BrightShape.z), 1.0);
}

float4 Down(float2 uv : TEXCOORD0) : COLOR
{
    return float4(Soft13(LevelS, uv, Texel.xy), 1.0);
}

float4 Up(float2 uv : TEXCOORD0) : COLOR
{
    // The smaller level spread with a 3x3 tent over this one.
    float2 t = Texel.xy;
    float3 tent = Sample(WideS, uv) * 4.0;
    tent += (Sample(WideS, uv + float2(-t.x, 0)) + Sample(WideS, uv + float2(t.x, 0)) +
             Sample(WideS, uv + float2(0, -t.y)) + Sample(WideS, uv + float2(0, t.y))) * 2.0;
    tent += Sample(WideS, uv - t) + Sample(WideS, uv + t) + Sample(WideS, uv + float2(t.x, -t.y)) +
            Sample(WideS, uv + float2(-t.x, t.y));
    return float4(Sample(LevelS, uv) + tent / 16.0 * Texel.z, 1.0);
}

float3 ViewRay(float2 uv)
{
    return float3((uv.x * 2.0 - 1.0) / Projection.x, (1.0 - uv.y * 2.0) / Projection.y, 1.0);
}

// The surface's normal in view space, from the depth (the smaller step each way, so an edge does not count).
float3 Normal(float2 uv, float z)
{
    float2 px = Screen.xy * 1.5;
    float3 p = ViewRay(uv) * z;
    float3 r = ViewRay(uv + float2(px.x, 0)) * Distance(uv + float2(px.x, 0)) - p;
    float3 l = p - ViewRay(uv - float2(px.x, 0)) * Distance(uv - float2(px.x, 0));
    float3 d = ViewRay(uv + float2(0, px.y)) * Distance(uv + float2(0, px.y)) - p;
    float3 u = p - ViewRay(uv - float2(0, px.y)) * Distance(uv - float2(0, px.y));
    float3 dx = abs(r.z) < abs(l.z) ? r : l;
    float3 dy = abs(d.z) < abs(u.z) ? d : u;
    float3 n = normalize(cross(dy, dx));
    return dot(n, -p) < 0.0 ? -n : n;
}

// Ambient occlusion: how much of the open air around a surface point is closed off by what is next to it (12
// points on a turning spiral within the radius, from the depth). Corners, doorways, the ground under eaves and walls
// darken; open ground does not.
float Occlusion(float2 uv, float z, float2 pixel)
{
    float3 p = ViewRay(uv) * z;
    float3 n = Normal(uv, z);
    float radius = Shade.y;
    // The radius on screen at this distance (in uv), never under a few pixels or over a fifth of the screen.
    float2 span = clamp(radius * Projection.xy * 0.5 / z, Screen.xy * 3.0, 0.2);
    // The same spiral at every pixel: a per-pixel turn showed as fine diagonal lines on smooth surfaces.
    float closed = 0.0;
    [unroll]
    for (int i = 0; i < 16; i++)
    {
        float t = (i + 0.5) / 16.0;
        float a = 0.4 + i * 2.3999632;                    // the golden angle
        float2 at = uv + float2(cos(a), sin(a)) * span * t;
        float3 q = ViewRay(at) * Distance(at);
        float3 d = q - p;
        float l = length(d);
        float range = saturate(1.0 - l / radius);
        closed += saturate(dot(n, d / max(l, 1e-3)) - 0.15) * range;
    }
    return saturate(1.0 - closed / 16.0 * 2.2);
}

// The point lights: on the surface (by distance and how it faces each), and in the air along the view ray (the
// light scattered toward the eye: the integral of 1 / distance squared along the ray, closed form).
void PointLights(float2 uv, float z, bool sky, float3 albedo, out float3 onSurface, out float3 inAir)
{
    onSurface = 0.0;
    inAir = 0.0;
    float3 ray = ViewRay(uv);
    float3 p = ray * z;
    float3 v = normalize(ray);
    float s = sky ? 300.0 : length(p);
    float3 n = sky ? float3(0, 0, -1) : Normal(uv, z);
    [unroll]
    for (int i = 0; i < kLights; i++)
    {
        if (i < Lights.x)
        {
            float3 at = LightAt[i * 2].xyz;
            float reach = max(LightAt[i * 2].w, 0.5);
            float3 colour = LightAt[i * 2 + 1].rgb;
            if (!sky)
            {
                float3 toLight = at - p;
                float d = length(toLight);
                float fall = saturate(1.0 - (d / reach) * (d / reach));
                fall *= fall;
                float facing = saturate(dot(n, toLight / max(d, 1e-3)) * 0.85 + 0.15);
                onSurface += colour * albedo * fall * facing / (1.0 + d * d * 0.04);
            }
            float tc = dot(at, v);
            float h = sqrt(max(dot(at, at) - tc * tc, 0.04));
            float scatter = (atan((s - tc) / h) - atan(-tc / h)) / h;
            float near = saturate(1.0 - h / reach);
            inAir += colour * scatter * near * near;
        }
    }
}

float3 ToWorld(float3 v)
{
    return float3(dot(ViewX.xyz, v), dot(ViewY.xyz, v), dot(ViewZ.xyz, v));
}

// Smooth 3D value noise, three octaves: the mist's wisps.
float Hash(float3 p)
{
    p = frac(p * 0.3183099 + 0.1);
    p *= 17.0;
    return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float Noise(float3 x)
{
    float3 i = floor(x);
    float3 f = frac(x);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(Hash(i), Hash(i + float3(1, 0, 0)), f.x),
                     lerp(Hash(i + float3(0, 1, 0)), Hash(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(Hash(i + float3(0, 0, 1)), Hash(i + float3(1, 0, 1)), f.x),
                     lerp(Hash(i + float3(0, 1, 1)), Hash(i + float3(1, 1, 1)), f.x), f.y), f.z);
}

float Wisps(float3 p)
{
    return Noise(p) * 0.55 + Noise(p * 2.03 + 7.1) * 0.3 + Noise(p * 4.1 + 13.7) * 0.15;
}

// How much haze lies between the eye and a pixel: by distance (past its start) and, the camera known, by height
// (thicker low down), drifting in wisps.
float HazeAmount(float2 uv, float z, bool sky)
{
    float3 ray = float3((uv.x * 2.0 - 1.0) / Projection.x, (1.0 - uv.y * 2.0) / Projection.y, 1.0);
    float r = sky ? 1500.0 : length(ray) * z;
    float through = max(r - HazeShape.x, 0.0);
    float base = Haze.w * 0.01;
    float depth = base * through;
    float wisp = 1.0;
    if (Projection.w > 0.5)
    {
        float3 dir = normalize(ToWorld(ray));
        float falloff = max(HazeShape.y, 1e-4);
        base *= exp(-falloff * HazeShape.w);
        float dz = dir.z * falloff;
        depth = abs(dz) > 1e-4 ? base * (1.0 - exp(-dz * through)) / dz : base * through;
        // The wisps the ray passes through, averaged at three points along it (one point at up to 300 yards swept
        // through the noise as the camera turned: the far haze flickered), and gone by 400 yards: far off the
        // haze is even, and the sky takes none.
        float3 drift = float3(0.6, 0.2, 0.05) * Mist.w * Mist.z;
        float reach = min(r, 160.0);
        float size = 1.0 / max(Mist.y, 1.0);
        float sum = 0.0;
        for (int k = 0; k < 3; ++k)
        {
            float3 p = (Eye.xyz + dir * (reach * (k + 0.5) / 3.0)) * size + drift;
            sum += Noise(p) * 0.65 + Noise(p * 2.03 + 7.1) * 0.35;
        }
        float shown = smoothstep(8.0, 40.0, r) * (1.0 - smoothstep(120.0, 400.0, r));
        wisp = 1.0 + (sum / 3.0 - 0.5) * 3.0 * Mist.x * shown;
    }
    return saturate((1.0 - exp(-depth * wisp)) * HazeShape.z);
}

// The scene's lamps, in 64-pixel cells. Every pixel of a cell is read (32 x 32 filtered taps, each the average of
// 2 x 2 pixels): a sparse grid missed a small lamp or caught it as the camera moved, so its light flickered.
// A lamp is what is past the threshold AND stands out from what is about it (the mean of the 3 x 3 cells around):
// a roof or a wall lit by the moon or by a lamp is about as bright as its surroundings and lights nothing itself.
// A cell's light fades out near the screen's edges (a lamp turning out of view goes softly, it does not pop).
// Emit: the cell's light (rgb) and the mean brightness about it (a); Where: where in the cell that light is (its
// brightness-weighted centre on screen) and how far (the nearest surface right about its light: a lamp's glass is
// drawn without depth, so its own pixels hold what is behind it; its frame and post are the nearest). Texel: the
// screen's pixel (x, y), the threshold, its softness.
float LampWeight(float3 c, float mean)
{
    float l = dot(c, kLuma);
    return smoothstep(Texel.z - Texel.w, Texel.z + Texel.w, l) * smoothstep(1.6, 3.0, l / (mean + 0.04));
}

float2 LampTap(float2 uv, int x, int y)
{
    return uv + Texel.xy * (float2(x, y) * 2.0 - 30.0);
}

float EdgeFade(float2 uv)
{
    float2 e = min(uv, 1.0 - uv);
    return smoothstep(0.0, 0.1, min(e.x, e.y));
}

float4 Emit(float2 uv : TEXCOORD0) : COLOR
{
    float mean = 0.0;
    [loop]
    for (int my = 0; my < 16; my++)
    {
        [loop]
        for (int mx = 0; mx < 16; mx++)
            mean += dot(Sample(SceneS, uv + Texel.xy * (float2(mx, my) * 12.0 - 90.0)), kLuma);
    }
    mean /= 256.0;
    float3 sum = 0.0;
    [loop]
    for (int y = 0; y < 32; y++)
    {
        [loop]
        for (int x = 0; x < 32; x++)
        {
            float3 c = Sample(SceneS, LampTap(uv, x, y));
            sum += c * LampWeight(c, mean);
        }
    }
    return float4(sum / 1024.0 * EdgeFade(uv), mean);
}

float4 Where(float2 uv : TEXCOORD0) : COLOR
{
    float mean = tex2Dlod(LevelS, float4(uv, 0, 0)).a;
    float2 centre = 0.0;
    float weight = 0.0, far = 0.0, farWeight = 0.0;
    [loop]
    for (int y = 0; y < 32; y++)
    {
        [loop]
        for (int x = 0; x < 32; x++)
        {
            float2 at = LampTap(uv, x, y);
            float w = LampWeight(Sample(SceneS, at), mean);
            [branch]
            if (w > 0.01)
            {
                centre += at * w;
                weight += w;
                // The nearest surface right about this light pixel (its own frame and post, however thin far
                // off), then averaged over the light's pixels: the least of them all jumped from the lamp to
                // whatever passed near it (a character, a branch), and the lamp's light jumped with it.
                float nearest = Distance(at);
                [unroll]
                for (int k = 0; k < 4; k++)
                {
                    float2 dir = float2(k == 0 ? 1 : (k == 1 ? -1 : 0), k == 2 ? 1 : (k == 3 ? -1 : 0));
                    nearest = min(nearest, Distance(at + dir * Texel.xy * 4.0));
                    nearest = min(nearest, Distance(at + dir * Texel.xy * 10.0));
                }
                [flatten]
                if (nearest < kSky)
                {
                    far += nearest * w;
                    farWeight += w;
                }
            }
        }
    }
    // How much of a lamp the cell holds, eased in (a cut-off at one weight made it pop as it crossed).
    float present = smoothstep(0.02, 0.15, weight) * smoothstep(0.01, 0.08, farWeight);
    if (present <= 0.0)
        return 0.0;
    return float4(centre / weight, far / farWeight, present);
}

// Gather: at a quarter of the screen, the light each surface point takes from the lamp cells about it (within 6
// cells; each faded by how far it is on screen, so a lamp does not pop in or out as the camera moves), by distance
// (within Texel.w yards) and by how the surface faces it; summed with a soft limit, so many lamps together, or one
// near, never blind. Texel here: the cells' size (x, y), the gain, the reach.
float4 Gather(float2 uv : TEXCOORD0) : COLOR
{
    float z = Distance(uv);
    if (z >= kSky)
        return 0.0;
    float3 p = ViewRay(uv) * z;
    float3 n = Normal(uv, z);
    float reach = Texel.w;
    float2 cell = (floor(uv / Texel.xy) + 0.5) * Texel.xy;
    float3 light = 0.0;
    [loop]
    for (int y = -6; y <= 6; y++)
    {
        [loop]
        for (int x = -6; x <= 6; x++)
        {
            float2 at = cell + float2(x, y) * Texel.xy;
            float4 where = tex2Dlod(WideS, float4(at, 0, 0));
            if (where.w > 0.0)
            {
                float onScreen = smoothstep(6.0, 4.0, length((where.xy - uv) / Texel.xy));
                // The cell's light by how far the lamp is: a lamp covers fewer pixels further off (made up for
                // within limits: a far bright speck is not a floodlight).
                float3 e = tex2Dlod(LevelS, float4(at, 0, 0)).rgb * clamp(where.z * where.z / 225.0, 0.5, 2.0) * where.w;
                float3 q = ViewRay(where.xy) * where.z;
                float3 toLamp = q - p;
                float d = length(toLamp);
                float fall = saturate(1.0 - (d / reach) * (d / reach));
                float facing = saturate(dot(n, toLamp / max(d, 1e-3)) * 0.8 + 0.2);
                light += e * fall * fall * facing * onScreen / (1.0 + d * d * 0.12);
            }
        }
    }
    light *= Texel.z;
    // Eased with the last frame's (BrightShape.x: how much of this frame's is taken): a lamp crossing from one cell to
    // the next, or a glowing spell or wing moving, no longer makes its light jump about.
    float3 now = light / (1.0 + dot(light, kLuma));
    float3 last = tex2Dlod(GatherS, float4(uv, 0, 0)).rgb;
    return float4(lerp(last, now, BrightShape.x), 1.0);
}

// ---- The experimental lighting (.efex): the sun on screen and its shafts ----

// The sun on screen in three small steps (a full search in one pixel would be thousands of reads in a row):
//  SunCells:  64 x 36 cells, each the mean brightness of its sky (16 reads), and how much of it is sky.
//  SunBlocks: 8 x 6 blocks of 8 x 6 cells: the brightest sky weighted toward the hottest (brightness to the 12th),
//             summed with where it is, and the brightest cell.
//  SunFind:   one pixel: the weighted centre of the 48 blocks, how bright it is, eased with the last frame's (s2).
// SunTexel (c0): the cell's size on screen (x, y); for SunFind: how fast the place follows (z), the strength (w).
float4 SunTexel : register(c0);

float4 SunCells(float2 uv : TEXCOORD0) : COLOR
{
    float sum = 0.0, sky = 0.0;
    [unroll]
    for (int y = 0; y < 4; y++)
    {
        [unroll]
        for (int x = 0; x < 4; x++)
        {
            float2 at = uv + SunTexel.xy * (float2(x, y) - 1.5) / 4.0;
            float s = Distance(at) >= kSky ? 1.0 : 0.0;
            sum += dot(Sample(SceneS, at), kLuma) * s;
            sky += s;
        }
    }
    return float4(sky > 0.0 ? sum / sky : 0.0, sky / 16.0, 0.0, 1.0);
}

float4 SunBlocks(float2 uv : TEXCOORD0) : COLOR
{
    // uv: this block's centre; SunTexel.xy: one cell.
    float3 sum = 0.0;
    float peak = 0.0;
    [unroll]
    for (int y = 0; y < 6; y++)
    {
        [unroll]
        for (int x = 0; x < 8; x++)
        {
            float2 at = uv + SunTexel.xy * (float2(x, y) - float2(3.5, 2.5));
            float4 cell = tex2Dlod(LevelS, float4(at, 0, 0));
            // Open sky about it too: a lamp's glass, a fire or a spell is drawn without depth, so it reads as
            // bright sky, and the sun jumped from one to the next. The sun stands in the open sky; they do not.
            float open = cell.y;
            [unroll]
            for (int k = 0; k < 4; k++)
            {
                float2 dir = float2(k == 0 ? 1 : (k == 1 ? -1 : 0), k == 2 ? 1 : (k == 3 ? -1 : 0));
                open = min(open, tex2Dlod(LevelS, float4(at + dir * SunTexel.xy, 0, 0)).y);
            }
            open = smoothstep(0.5, 0.9, open);
            float l = cell.x * open;
            float w = pow(saturate(l), 12.0) * open;
            sum += float3(at * w, w);
            peak = max(peak, l);
        }
    }
    return float4(sum, peak);
}

float4 SunFind(float2 uv : TEXCOORD0) : COLOR
{
    float3 sum = 0.0;
    float peak = 0.0;
    [unroll]
    for (int y = 0; y < 6; y++)
    {
        [unroll]
        for (int x = 0; x < 8; x++)
        {
            float4 block = tex2Dlod(WideS, float4((float2(x, y) + 0.5) / float2(8.0, 6.0), 0, 0));
            sum += block.xyz;
            peak = max(peak, block.w);
        }
    }
    float4 last = tex2Dlod(LevelS, float4(0.5, 0.5, 0, 0));
    // How much of a sun this is: the sky's brightest spot near white (the sun's glow), not a blue sky's top.
    float strength = sum.z > 1e-5 ? smoothstep(0.62, 0.92, peak) : 0.0;
    float2 at = sum.z > 1e-5 ? sum.xy / sum.z : last.xy;
    // A sun just found jumps into place; one already shining follows the camera quickly but not jittering.
    float follow = last.z < 0.05 ? 1.0 : SunTexel.z;
    return float4(lerp(last.xy, at, follow), lerp(last.z, strength, SunTexel.w), 1.0);
}

// Shafts: at a quarter of the screen, each pixel marches toward the sun over the scene, gathering the bright sky it
// crosses (what stands against the sky, trees and roofs, blocks it): light falling through the gaps in the canopy.
// ShaftShape (c0): how far toward the sun it marches (share), the sky's threshold, the decay per step, 1 / aspect.
float4 ShaftShape : register(c0);

float4 Shafts(float2 uv : TEXCOORD0) : COLOR
{
    float4 sun = tex2Dlod(SunS, float4(0.5, 0.5, 0, 0));
    [branch]
    if (sun.z < 0.01)
        return 0.0;
    static const int kSteps = 40;
    float2 stride = (sun.xy - uv) * ShaftShape.x / kSteps;
    float2 at = uv;
    float decay = 1.0;
    float3 sum = 0.0;
    [loop]
    for (int i = 0; i < kSteps; i++)
    {
        at += stride;
        float3 c = Sample(SceneS, at);
        float sky = Distance(at) >= kSky ? 1.0 : 0.0;
        float l = dot(c, kLuma);
        sum += c * saturate((l - ShaftShape.y) / max(1.0 - ShaftShape.y, 0.05)) * sky * decay;
        decay *= ShaftShape.z;
    }
    // Brighter near the sun, fading out across the screen.
    float2 off = (uv - sun.xy) * float2(1.0, ShaftShape.w);
    float near = 1.0 / (1.0 + dot(off, off) * 6.0);
    return float4(sum / kSteps * near * 2.5, 1.0);
}

float4 Final(float2 uv : TEXCOORD0, float2 pixel : VPOS) : COLOR
{
    float3 scene = Sample(SceneS, uv);
    // Compare: the left half untouched.
    if (Shade.w > 0.5 && uv.x < 0.5)
        return float4(scene, 1.0);
    float z = Distance(uv);
    bool sky = z >= kSky;
    float3 bloom = Sample(LevelS, uv) / 5.0;          // five levels summed
    float3 wide = Sample(WideS, uv) / 3.0;            // the three widest
    float night = Night.x;

    // The mood, day and night alike: the shade darker and colder; what is lit (sunlit walls by day; lamps,
    // windows, fire and spells by night) keeps its light. What the game already left deep in shadow is not darkened
    // further (it fades in over the mid-tones): a zone already dark by night (Orgrimmar's canyon) keeps its detail
    // instead of sinking to black.
    float l = dot(scene, kLuma);
    float keep = smoothstep(Night.z, Night.w, l);
    float spared = max(keep, 1.0 - smoothstep(0.02, 0.14, l));
    float3 colour = scene * lerp(Night.y, 1.0, spared);
    float grey = dot(colour, kLuma);
    colour = lerp(colour, grey * NightLook.yzw, NightLook.x * (1.0 - spared));

    // Ambient occlusion (by night less: little ambient light is left to block).
    float ao = 1.0;
    if (!sky && Shade.x > 0.0 && z < 300.0)
    {
        ao = Occlusion(uv, z, pixel);
        ao = lerp(1.0, ao, Shade.x * lerp(1.0, Shade.z, night) * (1.0 - keep));
        colour *= ao;
    }

    // Experimental weather on the surfaces (the camera known, within 400 yards, fading out toward it). Rain: the
    // ground darker and richer as it wets, upward faces taking a sheen of the sky at a glancing angle, and puddles
    // (patches of the flattest ground, in the world, so they stay put) mirroring the sky and the lights, rippling.
    // Snow: settling on what faces up, in drifts, lit as the surface under it is.
    float3 skyLight = Haze.rgb * lerp(1.0 + Split.z, Light.w, night);
    float3 wxShow = 0.0;
    if (Exp.x > 0.5 && !sky && Projection.w > 0.5 && z < 400.0 && Wx.x + Wx.y > 0.002)
    {
        float3 v = ViewRay(uv) * z;
        float3 nView = Normal(uv, z);
        float3 n = ToWorld(nView);
        float3 pos = Eye.xyz + ToWorld(v);
        float up = saturate(n.z);
        float near = 1.0 - smoothstep(150.0, 400.0, z);
        float facing = saturate(dot(nView, -normalize(v)));
        float fresnel = 0.04 + 0.96 * pow(1.0 - facing, 5.0);
        float wet = saturate(Wx.x) * near;
        float lw = dot(colour, kLuma);
        colour = lerp(colour, max(lerp(lw.xxx, colour, 1.2), 0.0) * 0.68, wet * 0.6);
        float puddle = smoothstep(0.5, 0.66, Wisps(float3(pos.xy * 0.12, 0.0))) * pow(up, 8.0) * WxLook.x;
        float rings = Noise(float3(pos.xy * 4.0, Mist.w * 5.0));
        float sheen = wet * (up * up * 0.22 + puddle * (0.75 + 0.25 * rings)) * saturate(fresnel * 1.6 + 0.15);
        colour = lerp(colour, skyLight * 0.9 + wide * 1.5, saturate(sheen));
        float drift = Noise(pos * 0.35) - 0.5;
        float cover = saturate(Wx.y) * near * smoothstep(0.45, 0.8, up + drift * 0.4);
        float3 snowLit = float3(0.9, 0.94, 1.0) * saturate(lw * 1.8 + 0.1);
        colour = lerp(colour, snowLit, cover * 0.85);
        wxShow = float3(puddle * wet, sheen, cover);
    }

    // The lights' spill: the wide light falls on the ground and walls about each light, in their own colour.
    // What already shines (a lit window, a moonlit roof) takes little more: no glare where the light already is.
    float lift = 1.0 - 0.6 * keep;
    float3 spill = sky ? 0.0 : wide * (0.2 + scene) * Light.y * (0.35 + 0.65 * night) * lift;
    colour += spill;

    // Haze: the game's haze colour (dimmer by night), and the lights glowing through it.
    float haze = HazeAmount(uv, z, sky);
    float3 hazeLight = Haze.rgb * lerp(1.0 + Split.z, Light.w, night);
    // Experimental: the sun's light scattered in the air toward it, warm (a hazy afternoon looking into the sun):
    // the haze glows that way, and the air over everything in front of the sun a little.
    float3 sunward = 0.0;
    float4 sun = 0.0;
    if (Exp.x > 0.5)
    {
        sun = tex2Dlod(SunS, float4(0.5, 0.5, 0, 0));
        float s = sun.z * (1.0 - night);
        float2 off = (uv - sun.xy) * float2(Screen.z, 1.0) / max(ScatterColour.w, 0.1);
        float d = length(off);
        float phase = exp(-d * 2.2) * 0.75 + exp(-d * 9.0) * 0.6;
        hazeLight *= 1.0 + phase * Exp.z * s * 1.5;
        hazeLight = lerp(hazeLight, ScatterColour.rgb * dot(hazeLight, kLuma) * 1.2, saturate(phase * Exp.z * s));
        sunward = ScatterColour.rgb * phase * s * Exp.z * (0.12 + haze * 0.6) * 0.5;
    }
    colour = lerp(colour, hazeLight, haze);
    colour += sunward;
    // The light behind and within the haze glowing through it (by day the sunlit air: Split.w).
    float3 halos = wide * haze * Light.z * lerp(Split.w, 1.0, night) * 4.0;
    colour += halos;

    // The scene's own lamps lighting what is about them (their colour on the surface's).
    float3 lamps = 0.0;
    if (!sky && Glow.z > 0.5)
    {
        lamps = Sample(GatherS, uv) * (scene * 1.6 + 0.04) * Glow.x * lerp(Glow.y, 1.0, night) * lift;
        colour += lamps;
    }

    // The point lights: brighter by night (by day they show by Lights.w).
    float3 lit = 0.0, glow = 0.0;
    if (Lights.x > 0.5)
    {
        PointLights(uv, z, sky, scene * 1.6 + 0.04, lit, glow);
        float shown = lerp(Lights.w, 1.0, night);
        lit *= Lights.y * shown;
        glow *= Lights.z * shown * (0.3 + haze * 2.0) * 0.15;
        colour += lit + glow;
    }

    // Bloom.
    colour += bloom * Light.x;

    // Experimental weather in the air: rain's streaks (thin, long, falling, two depths) catching the haze's light,
    // and a storm's lightning flashing over the sky and, less, the world.
    if (Exp.x > 0.5)
    {
        if (Wx.z > 0.002)
        {
            float t = Mist.w;
            float2 p = pixel + float2(pixel.y * 0.12, 0.0);
            float near = Noise(float3(p.x * 0.45, p.y * 0.011 - t * 26.0, t * 0.4));
            float far = Noise(float3(p.x * 0.9 + 31.0, p.y * 0.025 - t * 18.0, t * 0.4 + 5.0));
            float streak = smoothstep(0.74, 0.92, near) + smoothstep(0.78, 0.93, far) * 0.5;
            colour += (skyLight * 0.7 + 0.06) * streak * Wx.z * 0.14;
        }
        colour += Wx.w * float3(0.85, 0.9, 1.0) * (sky ? 0.55 : 0.18 + haze * 0.4);
        colour = lerp(colour, hazeLight, WxLook.z * 0.08 * Noise(float3(pixel * 0.6, Mist.w * 40.0)));
    }

    // Experimental: the sun's shafts through the gaps against the sky, by day.
    float3 shafts = 0.0;
    if (Exp.x > 0.5)
    {
        shafts = Sample(ShaftS, uv) * ShaftColour.rgb * Exp.y * sun.z * (1.0 - night);
        colour += shafts * (sky ? 0.5 : 1.0);
    }

    if (Eye.w > 0.5)
    {
        if (Eye.w < 1.5)
            return float4(bloom * Light.x, 1.0);
        if (Eye.w < 2.5)
            return float4(lerp(0.0, hazeLight, haze) + halos, 1.0);
        if (Eye.w < 3.5)
            return float4(lerp(float3(1, 1, 1), float3(0.1, 0.15, 0.4), (1.0 - Night.y) * (1.0 - keep)), 1.0);
        if (Eye.w < 4.5)
            return float4(spill, 1.0);
        if (Eye.w < 5.5)
            return float4(lit + glow + lamps, 1.0);
        if (Eye.w < 6.5)
            return float4(ao.xxx, 1.0);
        if (Eye.w > 7.5)
            return float4(wxShow, 1.0);
        // Experimental: the shafts and the sunward light alone, the sun's place marked.
        float mark = smoothstep(0.012, 0.006, length((uv - sun.xy) * float2(Screen.z, 1.0))) * sun.z;
        return float4(shafts + sunward + float3(mark, 0.0, 0.0), 1.0);
    }

    // The colour grade: exposure, the tint (keeping brightness), saturation, contrast, a soft shoulder for the
    // highlights the light added, the vignette.
    colour *= Grade.w;
    // By day: warm highlights, cool shadows (the light of a sunny afternoon).
    float day = 1.0 - night;
    float bright = saturate(dot(colour, kLuma) * 1.4);
    float3 warm = float3(1.0 + Split.x, 1.0 + Split.x * 0.35, 1.0 - Split.x * 0.6);
    float3 cool = float3(1.0 - Split.y * 0.5, 1.0 - Split.y * 0.1, 1.0 + Split.y);
    colour *= lerp(1.0, lerp(cool, warm, smoothstep(0.15, 0.75, bright)), day);
    float3 tinted = colour * Tint.rgb / max(dot(Tint.rgb, kLuma), 0.05);
    colour = lerp(colour, tinted, Tint.a);
    grey = dot(colour, kLuma);
    colour = max(lerp(grey.xxx, colour, Grade.x), 0.0);
    colour = max((colour - 0.5) * Grade.y + 0.5, 0.0);
    if (Exp.x > 0.5)
    {
        // Vibrance: the duller colours richer, what is already vivid (and skin) left nearly as it is.
        float vivid = max(colour.r, max(colour.g, colour.b)) - min(colour.r, min(colour.g, colour.b));
        grey = dot(colour, kLuma);
        colour = max(lerp(grey.xxx, colour, 1.0 + Exp.w * (1.0 - saturate(vivid * 2.0))), 0.0);
        // A filmic curve on the brightness (hue and saturation kept): deeper shadows, a softer roll into the light.
        float l0 = dot(colour, kLuma);
        float lc = saturate(l0);
        float curved = lerp(lc, lc * lc * (3.0 - 2.0 * lc), ShaftColour.w) + max(l0 - 1.0, 0.0);
        colour *= curved / max(l0, 1e-4);
        // Indoors: the dark lifted (a gamma on the brightness, hue kept): a dungeon's shadows opened, its lights
        // kept bright.
        if (WxLook.w > 0.001)
        {
            float li = max(dot(colour, kLuma), 0.0);
            float lifted = pow(saturate(li), 1.0 / (1.0 + WxLook.w)) + max(li - 1.0, 0.0);
            colour *= lifted / max(li, 1e-4);
        }
    }
    float shoulder = Screen.w;
    float3 over = max(colour - shoulder, 0.0);
    colour = min(colour, shoulder) + over / (1.0 + over / max(1.0 - shoulder, 1e-3));
    float2 c = (uv - 0.5) * float2(Screen.z, 1.0);
    colour *= 1.0 - Grade.z * smoothstep(0.35, 1.1, length(c));
    return float4(colour, 1.0);
}
