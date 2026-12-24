// Emberforge accounts API: launcher sign-in, game auto-login tickets and invite-only sign-up.
// Runs next to the game server (docker compose service ac-accounts) behind Caddy, which gives it HTTPS.
// Reads and writes acore_auth directly: accounts use the same SRP6 salt + verifier the authserver checks.
'use strict';

const http = require('http');
const crypto = require('crypto');
const mysql = require('mysql2/promise');

const PORT = Number(process.env.PORT || 8080);
const SESSION_DAYS = 30;
const RESET_SECONDS = 3600;
const SITE_URL = (process.env.SITE_URL || 'https://projectemberforge.com').replace(/\/$/, '');
const CHAR_DB = process.env.CHAR_DB || 'acore_characters';
// Where the API is reached from outside (Caddy): profile picture links point here.
const PUBLIC_URL = (process.env.PUBLIC_URL || 'https://account.projectemberforge.com/v1').replace(/\/$/, '');
const AVATAR_BYTES = 300 * 1024;
// Staff: accounts with at least this GM level (account_access) review sign-up applications.
const STAFF_LEVEL = Number(process.env.STAFF_GMLEVEL || 2);
const INVITE_DAYS = 14;
const TICKET_SECONDS = 120;
const ORIGINS = (process.env.ALLOWED_ORIGINS ||
  'https://projectemberforge.com,https://www.projectemberforge.com,http://localhost:3000').split(',');

const db = mysql.createPool({
  host: process.env.DB_HOST || 'ac-database',
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER || 'root',
  password: process.env.DB_PASSWORD || 'password',
  database: process.env.DB_NAME || 'acore_auth',
  connectionLimit: 5,
});

// ---------- SRP6 (AzerothCore's Acore::Crypto::SRP6) ----------
const N = BigInt('0x894B645E89E1535BBDAD5B8B290650530801B18EBFBF5E8FAB3C82872A3E9BB7');
const g = 7n;
const leToBig = (buf) => BigInt('0x' + (Buffer.from(buf).reverse().toString('hex') || '0'));
function bigToLe(n, len) {
  const hex = n.toString(16).padStart(len * 2, '0');
  return Buffer.from(hex, 'hex').reverse();
}
function modPow(base, exp, mod) {
  let r = 1n;
  base %= mod;
  while (exp > 0n) {
    if (exp & 1n) r = (r * base) % mod;
    base = (base * base) % mod;
    exp >>= 1n;
  }
  return r;
}
const sha1 = (...parts) => crypto.createHash('sha1').update(Buffer.concat(parts.map((p) => Buffer.from(p)))).digest();
function verifierFor(username, password, salt) {
  const h1 = sha1(`${username.toUpperCase()}:${password.toUpperCase()}`);
  return bigToLe(modPow(g, leToBig(sha1(salt, h1)), N), 32);
}
function makeVerifier(username, password) {
  const salt = crypto.randomBytes(32);
  return { salt, verifier: verifierFor(username, password, salt) };
}

// ---------- Rules ----------
const NAME_RE = /^[A-Z0-9]{3,16}$/;
// The game uppercases passwords and only for Latin letters, so passwords stay printable ASCII.
const PASS_RE = /^[\x21-\x7e]{8,16}$/;
const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,}$/;
// Display names: 3 to 24 letters, numbers, spaces, - or _, starting and ending with a letter or number.
const DISPLAY_RE = /^[A-Za-z0-9](?:[A-Za-z0-9_-]| (?! ))*[A-Za-z0-9]$/;
const validDisplay = (n) => n.length >= 3 && n.length <= 24 && DISPLAY_RE.test(n);
const PASS_RULE = 'The password must be 8 to 16 characters: letters, numbers and symbols, no spaces.';
const TICKET_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const randomCode = (len) => Array.from(crypto.randomBytes(len), (b) => TICKET_CHARS[b % TICKET_CHARS.length]).join('');
const now = () => Math.floor(Date.now() / 1000);
const tokenHash = (token) => crypto.createHash('sha256').update(token).digest();

// ---------- Rate limits (per IP, in memory) ----------
const buckets = new Map();
function limited(key, max, seconds) {
  const t = Date.now();
  const b = buckets.get(key);
  if (!b || b.reset < t) {
    buckets.set(key, { n: 1, reset: t + seconds * 1000 });
    return false;
  }
  b.n += 1;
  return b.n > max;
}
setInterval(() => {
  const t = Date.now();
  for (const [k, b] of buckets) if (b.reset < t) buckets.delete(k);
}, 60_000).unref();

// ---------- HTTP helpers ----------
class Fail extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}
function send(res, status, body, origin) {
  const headers = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' };
  if (origin && ORIGINS.includes(origin)) {
    headers['Access-Control-Allow-Origin'] = origin;
    headers['Vary'] = 'Origin';
  }
  res.writeHead(status, headers);
  res.end(JSON.stringify(body));
}
function readBody(req, maxBytes = 16 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    // Too large: the rest is read and dropped, so the sender still gets the answer.
    req.on('data', (c) => {
      size += c.length;
      if (size <= maxBytes) chunks.push(c);
      else if (size > maxBytes * 4) req.destroy();
    });
    req.on('end', () => {
      if (size > maxBytes) return reject(new Fail(413, 'That is too large to send.'));
      if (!chunks.length) return resolve({});
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')));
      } catch {
        reject(new Fail(400, 'Bad request.'));
      }
    });
    req.on('error', reject);
  });
}
const clientIp = (req) => (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || req.socket.remoteAddress || '';

async function sessionAccount(req) {
  const m = /^Bearer ([A-Za-z0-9_-]{20,})$/.exec(req.headers.authorization || '');
  if (!m) throw new Fail(401, 'Please sign in.');
  const [rows] = await db.query(
    'SELECT a.id, a.username, a.email FROM titan_session s JOIN account a ON a.id = s.account_id ' +
      'WHERE s.token_hash = ? AND s.expires_at > ?',
    [tokenHash(m[1]), now()]);
  if (!rows.length) throw new Fail(401, 'Your sign-in has expired. Please sign in again.');
  return { ...rows[0], tokenHash: tokenHash(m[1]) };
}

// ---------- Email (Resend) ----------
async function sendMail(to, subject, text, html) {
  if (!process.env.RESEND_API_KEY) {
    console.warn(`mail: RESEND_API_KEY is not set, so "${subject}" to ${to} was not sent`);
    return false;
  }
  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { Authorization: `Bearer ${process.env.RESEND_API_KEY}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      from: process.env.MAIL_FROM || 'Project Emberforge <no-reply@projectemberforge.com>',
      to: [to], subject, text, html,
    }),
  });
  if (!res.ok) console.error(`mail: Resend answered ${res.status}: ${await res.text().catch(() => '')}`);
  return res.ok;
}

const esc = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
// The same plain look for every email: a heading, paragraphs (already HTML-escaped) and maybe a button.
function mailHtml(title, paragraphs, button) {
  const btn = button ? `<p style="margin:28px 0"><a href="${esc(button.href)}" style="background:#e6b552;` +
    'color:#2a1a04;padding:12px 26px;text-decoration:none;font-weight:bold;letter-spacing:1px">' +
    `${esc(button.label)}</a></p>` : '';
  return '<div style="font-family:Georgia,serif;max-width:560px;margin:0 auto;padding:24px;color:#222">' +
    `<h2 style="color:#8a5a1c;margin:0 0 16px">${esc(title)}</h2>` +
    paragraphs.map((p) => `<p style="line-height:1.5">${p}</p>`).join('') + btn +
    '<p style="color:#888;font-size:12px;margin-top:32px">Project Emberforge</p></div>';
}

// ---------- Account helpers ----------
const RACES = { 1: 'Human', 2: 'Orc', 3: 'Dwarf', 4: 'Night Elf', 5: 'Undead', 6: 'Tauren', 7: 'Gnome', 8: 'Troll',
  9: 'Void Elf', 10: 'Blood Elf', 11: 'Draenei' };

async function isStaff(id) {
  const [[row]] = await db.query('SELECT MAX(gmlevel) AS level FROM account_access WHERE id = ?', [id]);
  return (row?.level ?? 0) >= STAFF_LEVEL;
}

async function staffAccount(req) {
  const acc = await sessionAccount(req);
  if (!(await isStaff(acc.id))) throw new Fail(403, 'Only staff can see this.');
  return acc;
}

async function accountView(id) {
  const [[acc]] = await db.query(
    'SELECT a.username, a.email, UNIX_TIMESTAMP(a.joindate) AS joined, p.display_name, v.updated_at AS avatar ' +
      'FROM account a LEFT JOIN titan_profile p ON p.account_id = a.id ' +
      'LEFT JOIN titan_avatar v ON v.account_id = a.id WHERE a.id = ?', [id]);
  const staff = await isStaff(id);
  let characters = [];
  try {
    const [rows] = await db.query(
      `SELECT name, level, race, online FROM \`${CHAR_DB}\`.characters ` +
        'WHERE account = ? AND deleteInfos_Account IS NULL ORDER BY level DESC, name', [id]);
    characters = rows.map((c) => ({
      name: c.name, level: c.level, race: RACES[c.race] || 'Unknown', online: !!c.online,
    }));
  } catch (e) {
    console.error('characters:', e.message);
  }
  return {
    name: acc.username,
    displayName: acc.display_name || acc.username.charAt(0) + acc.username.slice(1).toLowerCase(),
    email: (acc.email || '').toLowerCase(),
    joined: acc.joined,
    avatarUrl: acc.avatar && staff ? `${PUBLIC_URL}/avatar/${id}?v=${acc.avatar}` : null,
    staff,
    characters,
  };
}

// Profile pictures: only PNG, JPEG or WebP, told apart by their first bytes rather than by what the sender claims.
function imageType(buf) {
  if (buf.length > 8 && buf.subarray(0, 8).equals(Buffer.from('89504e470d0a1a0a', 'hex'))) return 'image/png';
  if (buf.length > 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return 'image/jpeg';
  if (buf.length > 12 && buf.toString('latin1', 0, 4) === 'RIFF' && buf.toString('latin1', 8, 12) === 'WEBP') {
    return 'image/webp';
  }
  return null;
}

async function setPassword(conn, id, username, password) {
  const { salt, verifier } = makeVerifier(username, password);
  await conn.query('UPDATE account SET salt = ?, verifier = ?, failed_logins = 0 WHERE id = ?', [salt, verifier, id]);
  await conn.query('DELETE FROM titan_launch_ticket WHERE account_id = ?', [id]);
}

async function displayNameTaken(conn, name, exceptId) {
  const [rows] = await conn.query('SELECT account_id FROM titan_profile WHERE display_name = ? AND account_id <> ?',
    [name, exceptId || 0]);
  return rows.length > 0;
}

async function banReason(accountId, ip) {
  const [rows] = await db.query(
    'SELECT banreason FROM account_banned WHERE id = ? AND active = 1 ' +
      'AND (unbandate > UNIX_TIMESTAMP() OR unbandate = bandate) ' +
      'UNION SELECT banreason FROM ip_banned WHERE ip = ? ' +
      'AND (unbandate > UNIX_TIMESTAMP() OR unbandate = bandate) LIMIT 1',
    [accountId, ip]);
  return rows.length ? rows[0].banreason || 'No reason given.' : null;
}

async function inviteState(code) {
  if (typeof code !== 'string' || !/^[A-Z0-9]{8,32}$/.test(code)) return { error: 'This invite link is not valid.' };
  const [rows] = await db.query('SELECT expires_at, used_by FROM titan_invite WHERE code = ?', [code]);
  if (!rows.length) return { error: 'This invite link is not valid.' };
  if (rows[0].used_by !== null) return { error: 'This invite link has already been used to make an account.' };
  if (rows[0].expires_at <= now()) return { error: 'This invite link has expired. Ask for a new one.' };
  return { email: await inviteEmail(db, code) };
}

// An approved application's invite only works with the email that applied.
async function inviteEmail(conn, code) {
  const [rows] = await conn.query('SELECT email FROM titan_application WHERE invite_code = ?', [code]);
  return rows.length ? rows[0].email : null;
}

// ---------- Routes ----------
const routes = {
  'GET /v1/health': async () => ({ ok: true }),

  'POST /v1/auth/login': async (req) => {
    const ip = clientIp(req);
    if (limited(`login:${ip}`, 10, 60)) throw new Fail(429, 'Too many sign-in attempts. Wait a minute and try again.');
    const body = await readBody(req);
    const username = String(body.username || '').trim().toUpperCase();
    const password = String(body.password || '');
    const wrong = () => new Fail(401, 'Wrong account name or password.');
    if (!NAME_RE.test(username) || !password || password.length > 16) throw wrong();
    const [rows] = await db.query('SELECT id, username, email, salt, verifier FROM account WHERE username = ?',
      [username]);
    if (!rows.length) throw wrong();
    const given = verifierFor(username, password, rows[0].salt);
    if (!crypto.timingSafeEqual(given, Buffer.from(rows[0].verifier))) throw wrong();
    const acc = rows[0];
    const ban = await banReason(acc.id, ip);
    if (ban) throw new Fail(403, `This account is banned: ${ban}`);
    const token = crypto.randomBytes(32).toString('base64url');
    await db.query(
      'INSERT INTO titan_session (token_hash, account_id, created_at, expires_at, last_ip) VALUES (?, ?, ?, ?, ?)',
      [tokenHash(token), acc.id, now(), now() + SESSION_DAYS * 86400, ip]);
    return { token, account: await accountView(acc.id) };
  },

  'POST /v1/auth/logout': async (req) => {
    const acc = await sessionAccount(req);
    await db.query('DELETE FROM titan_session WHERE token_hash = ?', [acc.tokenHash]);
    return {};
  },

  'GET /v1/account': async (req) => accountView((await sessionAccount(req)).id),

  // The account's Emberforge Log reports, newest first (the reports themselves: GET /v1/logs/<id>).
  'GET /v1/logs': async (req) => {
    const acc = await sessionAccount(req);
    const [rows] = await db.query(
      `SELECT ${LOG_COLUMNS}, GROUP_CONCAT(c.name ORDER BY c.name SEPARATOR ', ') AS characters ` +
        `FROM ${OWNERS} o JOIN ${LOGS} l ON l.id = o.log_id ` +
        `LEFT JOIN \`${CHAR_DB}\`.characters c ON c.guid = o.guid ` +
        'WHERE o.account_id = ? GROUP BY l.id ORDER BY l.id DESC LIMIT 100', [acc.id]);
    return { logs: rows };
  },

  'POST /v1/account/display-name': async (req) => {
    const acc = await sessionAccount(req);
    if (limited(`display:${acc.id}`, 10, 600)) throw new Fail(429, 'Too many changes. Wait a few minutes.');
    const name = String((await readBody(req)).displayName || '').trim();
    if (!validDisplay(name)) {
      throw new Fail(400, 'Display names are 3 to 24 letters or numbers, and may use single spaces, - or _.');
    }
    if (await displayNameTaken(db, name, acc.id)) throw new Fail(409, 'That display name is taken. Try another.');
    await db.query(
      'INSERT INTO titan_profile (account_id, display_name, changed_at) VALUES (?, ?, ?) ' +
        'ON DUPLICATE KEY UPDATE display_name = VALUES(display_name), changed_at = VALUES(changed_at)',
      [acc.id, name, now()]);
    return accountView(acc.id);
  },

  // Changing the password signs every other launcher and browser out.
  'POST /v1/account/password': async (req) => {
    const acc = await sessionAccount(req);
    if (limited(`password:${acc.id}`, 5, 600)) throw new Fail(429, 'Too many tries. Wait a few minutes.');
    const body = await readBody(req);
    const current = String(body.current || '');
    const password = String(body.password || '');
    const [[row]] = await db.query('SELECT salt, verifier FROM account WHERE id = ?', [acc.id]);
    if (!current || current.length > 16 ||
      !crypto.timingSafeEqual(verifierFor(acc.username, current, row.salt), Buffer.from(row.verifier))) {
      throw new Fail(400, 'Your current password is not right.');
    }
    if (!PASS_RE.test(password)) throw new Fail(400, PASS_RULE);
    if (password.toUpperCase() === acc.username) throw new Fail(400, 'The password cannot be the account name.');
    await setPassword(db, acc.id, acc.username, password);
    await db.query('DELETE FROM titan_session WHERE account_id = ? AND token_hash <> ?', [acc.id, acc.tokenHash]);
    return { ok: true };
  },

  // A profile picture, sent as base64 in JSON. The launcher and website crop it to a 256 x 256 square first.
  // Staff only (GM level), for safety: players cannot put up pictures.
  'POST /v1/account/avatar': async (req) => {
    const acc = await sessionAccount(req);
    if (!(await isStaff(acc.id))) throw new Fail(403, 'Only staff can set a profile picture.');
    if (limited(`avatar:${acc.id}`, 10, 3600)) throw new Fail(429, 'Too many picture changes. Try again later.');
    const body = await readBody(req, Math.ceil(AVATAR_BYTES * 4 / 3) + 1024);
    const b64 = String(body.image || '').replace(/^data:image\/[a-z]+;base64,/, '');
    if (!/^[A-Za-z0-9+/]+={0,2}$/.test(b64)) throw new Fail(400, 'That picture could not be read.');
    const image = Buffer.from(b64, 'base64');
    if (image.length > AVATAR_BYTES) throw new Fail(413, 'That picture is too large. Use one under 300 KB.');
    const mime = imageType(image);
    if (!mime) throw new Fail(400, 'Use a PNG, JPEG or WebP picture.');
    await db.query(
      'REPLACE INTO titan_avatar (account_id, image, mime, updated_at) VALUES (?, ?, ?, ?)',
      [acc.id, image, mime, now()]);
    return accountView(acc.id);
  },

  'POST /v1/account/avatar/remove': async (req) => {
    const acc = await sessionAccount(req);
    await db.query('DELETE FROM titan_avatar WHERE account_id = ?', [acc.id]);
    return accountView(acc.id);
  },

  // Emails a reset link. The answer is the same whether or not the account exists.
  'POST /v1/password/forgot': async (req) => {
    const ip = clientIp(req);
    if (limited(`forgot:${ip}`, 5, 600)) throw new Fail(429, 'Too many requests. Wait a few minutes.');
    const login = String((await readBody(req)).login || '').trim().toUpperCase();
    const answer = { ok: true, message: 'If that account exists, a reset link is on its way to its email.' };
    if (!login || login.length > 255) return answer;
    const [rows] = await db.query('SELECT id, username, email FROM account WHERE username = ? OR email = ? LIMIT 1',
      [login, login]);
    if (!rows.length || !EMAIL_RE.test(rows[0].email || '')) return answer;
    const acc = rows[0];
    if (limited(`forgot-acc:${acc.id}`, 3, 3600)) return answer;
    const token = crypto.randomBytes(32).toString('base64url');
    await db.query('INSERT INTO titan_password_reset (token_hash, account_id, expires_at) VALUES (?, ?, ?)',
      [tokenHash(token), acc.id, now() + RESET_SECONDS]);
    const link = `${SITE_URL}/reset?token=${token}`;
    const text = `Someone asked to reset the password of the Project Emberforge account ${acc.username}.\n\n` +
      `Choose a new password here (the link works once, for one hour):\n${link}\n\n` +
      'If it was not you, ignore this email: your password stays the same.';
    const html = '<p>Someone asked to reset the password of the Project Emberforge account ' +
      `<b>${acc.username}</b>.</p>` +
      `<p><a href="${link}">Choose a new password</a> (the link works once, for one hour).</p>` +
      '<p>If it was not you, ignore this email: your password stays the same.</p>';
    await sendMail(acc.email.toLowerCase(), 'Reset your Project Emberforge password', text, html).catch((e) =>
      console.error('mail:', e.message));
    return answer;
  },

  'POST /v1/password/reset': async (req) => {
    if (limited(`reset:${clientIp(req)}`, 10, 600)) throw new Fail(429, 'Too many tries. Wait a few minutes.');
    const body = await readBody(req);
    const token = String(body.token || '');
    const password = String(body.password || '');
    const expired = 'This reset link has expired or was already used. Ask for a new one.';
    if (!/^[A-Za-z0-9_-]{20,}$/.test(token)) throw new Fail(400, expired);
    const [rows] = await db.query(
      'SELECT r.account_id, a.username FROM titan_password_reset r JOIN account a ON a.id = r.account_id ' +
        'WHERE r.token_hash = ? AND r.expires_at > ?', [tokenHash(token), now()]);
    if (!rows.length) throw new Fail(400, expired);
    const { account_id: id, username } = rows[0];
    if (!PASS_RE.test(password)) throw new Fail(400, PASS_RULE);
    if (password.toUpperCase() === username) throw new Fail(400, 'The password cannot be the account name.');
    await setPassword(db, id, username, password);
    await db.query('DELETE FROM titan_password_reset WHERE account_id = ?', [id]);
    await db.query('DELETE FROM titan_session WHERE account_id = ?', [id]);
    return { ok: true, name: username };
  },

  // A one-time game password for the game's login screen (GlueXML AccountLogin.lua logs in with it).
  'POST /v1/launch': async (req) => {
    const acc = await sessionAccount(req);
    if (limited(`launch:${acc.id}`, 10, 60)) throw new Fail(429, 'Too many launches. Wait a minute.');
    const ban = await banReason(acc.id, clientIp(req));
    if (ban) throw new Fail(403, `This account is banned: ${ban}`);
    const ticket = randomCode(16);
    const { salt, verifier } = makeVerifier(acc.username, ticket);
    await db.query(
      'REPLACE INTO titan_launch_ticket (account_id, salt, verifier, expires_at) VALUES (?, ?, ?, ?)',
      [acc.id, salt, verifier, now() + TICKET_SECONDS]);
    await db.query('UPDATE titan_session SET expires_at = ?, last_ip = ? WHERE token_hash = ?',
      [now() + SESSION_DAYS * 86400, clientIp(req), acc.tokenHash]);
    return { name: acc.username, ticket, expiresIn: TICKET_SECONDS };
  },

  'GET /v1/invite': async (req, url) => {
    if (limited(`invite:${clientIp(req)}`, 30, 60)) throw new Fail(429, 'Too many requests. Wait a minute.');
    const state = await inviteState(url.searchParams.get('code'));
    return state.error ? { valid: false, error: state.error } : { valid: true, email: state.email };
  },

  // Sign-up: anyone can apply; staff decide. The answer is the same whatever happens next, so it never tells
  // whether an email already has an account or an application.
  'POST /v1/apply': async (req) => {
    const ip = clientIp(req);
    if (limited(`apply:${ip}`, 3, 3600)) throw new Fail(429, 'Too many applications from here. Try again later.');
    const body = await readBody(req);
    const field = (k, max) => String(body[k] || '').trim().replace(/\s+/g, ' ').slice(0, max);
    const email = String(body.email || '').trim().toLowerCase();
    const discord = field('discord', 40);
    const friends = field('friends', 500);
    const heardFrom = field('heardFrom', 500);
    const about = field('about', 1000);
    if (!EMAIL_RE.test(email) || email.length > 255) throw new Fail(400, 'Enter a valid email address.');
    if (!friends) throw new Fail(400, 'Tell us whether you know anyone who already tests (or say no).');
    if (!heardFrom) throw new Fail(400, 'Tell us how you heard about Project Emberforge.');
    const answer = { ok: true, message: 'Application received. We will email you once the team has looked at it.' };
    if (limited(`apply-mail:${email}`, 2, 86400)) return answer;

    const [acc] = await db.query('SELECT username FROM account WHERE email = ? OR reg_mail = ? LIMIT 1',
      [email.toUpperCase(), email.toUpperCase()]);
    if (acc.length) {
      await sendMail(email, 'You already have a Project Emberforge account',
        `Someone applied to join Project Emberforge with this email, but it already has the account ` +
          `${acc[0].username}. Sign in with it, or reset its password here: ${SITE_URL}/forgot`,
        mailHtml('You already have an account', [
          `Someone applied to join with this email, but it already has the account <b>${esc(acc[0].username)}</b>.`,
          'Sign in with it. If you forgot the password, you can reset it.',
        ], { href: `${SITE_URL}/forgot`, label: 'Reset password' })).catch(() => {});
      return answer;
    }
    // Approved once is approved: no second application. Their link goes out again while it still works.
    const [approved] = await db.query(
      "SELECT p.invite_code, i.expires_at, i.used_by FROM titan_application p LEFT JOIN titan_invite i " +
        "ON i.code = p.invite_code WHERE p.email = ? AND p.status = 'approved' ORDER BY p.id DESC LIMIT 1", [email]);
    if (approved.length) {
      const inv = approved[0];
      if (inv.invite_code && inv.used_by === null && inv.expires_at > now()) {
        const link = `${SITE_URL}/register?invite=${inv.invite_code}`;
        await sendMail(email, 'Your Project Emberforge account link',
          `You were already approved to join Project Emberforge. Make your account here:\n${link}`,
          mailHtml('You are already approved', [
            'You were already approved to join Project Emberforge, so there is no need to apply again.',
            'Make your account with the button below. The link works once, with this email.',
          ], { href: link, label: 'Create your account' })).catch(() => {});
        throw new Fail(409, 'This email was already approved. We sent your account link to it again.');
      }
      throw new Fail(409, 'This email was already approved, so it cannot apply again. ' +
        'If your link expired, ask the team on Discord for a new one.');
    }
    const [open] = await db.query("SELECT id FROM titan_application WHERE email = ? AND status = 'pending'",
      [email]);
    if (open.length) return answer;
    await db.query(
      'INSERT INTO titan_application (email, discord, friends, heard_from, about, ip, created_at) ' +
        'VALUES (?, ?, ?, ?, ?, ?, ?)', [email, discord, friends, heardFrom, about, ip, now()]);
    console.log(`apply: ${email} from ${ip}`);
    // Optional heads-up to staff (comma-separated addresses), so the queue can be checked from a phone.
    for (const to of (process.env.STAFF_NOTIFY_EMAIL || '').split(',').map((t) => t.trim()).filter(Boolean)) {
      sendMail(to, `New Project Emberforge application: ${email}`,
        `${email} applied.\nKnows testers: ${friends}\nHeard from: ${heardFrom}\n\nReview: ${SITE_URL}/staff`,
        mailHtml('New application', [
          `<b>${esc(email)}</b>${discord ? ` (Discord: ${esc(discord)})` : ''} applied.`,
          `<b>Knows testers:</b> ${esc(friends)}`, `<b>Heard from:</b> ${esc(heardFrom)}`,
          ...(about ? [`<b>About:</b> ${esc(about)}`] : []),
        ], { href: `${SITE_URL}/staff`, label: 'Review applications' })).catch(() => {});
    }
    await sendMail(email, 'We got your Project Emberforge application',
      'Thanks for applying to Project Emberforge. The team reads every application; we will email you ' +
        'when it has been looked at.',
      mailHtml('Application received', [
        'Thanks for applying to Project Emberforge. The team reads every application, and we will email you ' +
          'when yours has been looked at.',
      ])).catch(() => {});
    return answer;
  },

  'GET /v1/staff/applications': async (req, url) => {
    await staffAccount(req);
    const status = ['pending', 'approved', 'denied'].includes(url.searchParams.get('status'))
      ? url.searchParams.get('status') : 'pending';
    const [rows] = await db.query(
      'SELECT p.id, p.email, p.discord, p.friends, p.heard_from AS heardFrom, p.about, p.status, p.reason, ' +
        'p.created_at AS createdAt, p.decided_at AS decidedAt, a.username AS decidedBy, ' +
        'i.used_by IS NOT NULL AS registered, u.username AS account ' +
        'FROM titan_application p LEFT JOIN account a ON a.id = p.decided_by ' +
        'LEFT JOIN titan_invite i ON i.code = p.invite_code LEFT JOIN account u ON u.id = i.used_by ' +
        `WHERE p.status = ? ORDER BY p.created_at ${status === 'pending' ? 'ASC' : 'DESC'} LIMIT 200`, [status]);
    const [counts] = await db.query('SELECT status, COUNT(*) AS n FROM titan_application GROUP BY status');
    return {
      applications: rows.map((r) => ({ ...r, registered: !!r.registered })),
      counts: Object.fromEntries(counts.map((c) => [c.status, c.n])),
    };
  },

  // Approve: a one-use invite for the applicant's email, sent to them. Deny: the reason, sent to them.
  'POST /v1/staff/applications/decide': async (req) => {
    const staff = await staffAccount(req);
    const body = await readBody(req);
    const id = Number(body.id);
    const approve = body.decision === 'approve';
    const reason = String(body.reason || '').trim().slice(0, 500);
    if (!Number.isInteger(id) || id < 1 || !['approve', 'deny'].includes(body.decision)) {
      throw new Fail(400, 'Bad request.');
    }
    if (!approve && reason.length < 3) throw new Fail(400, 'Write the reason the applicant will be sent.');
    const conn = await db.getConnection();
    let app;
    let code = null;
    try {
      await conn.beginTransaction();
      const [rows] = await conn.query('SELECT id, email, status FROM titan_application WHERE id = ? FOR UPDATE',
        [id]);
      if (!rows.length) throw new Fail(404, 'That application is gone.');
      app = rows[0];
      if (app.status !== 'pending') throw new Fail(409, `Someone already ${app.status} this application.`);
      if (approve) {
        code = randomCode(20);
        await conn.query('INSERT INTO titan_invite (code, note, created_at, expires_at) VALUES (?, ?, ?, ?)',
          [code, `application ${id}`, now(), now() + INVITE_DAYS * 86400]);
      }
      await conn.query(
        'UPDATE titan_application SET status = ?, reason = ?, invite_code = ?, decided_at = ?, decided_by = ? ' +
          'WHERE id = ?', [approve ? 'approved' : 'denied', reason, code, now(), staff.id, id]);
      await conn.commit();
    } catch (e) {
      await conn.rollback().catch(() => {});
      throw e;
    } finally {
      conn.release();
    }
    console.log(`apply: #${id} ${approve ? 'approved' : 'denied'} by ${staff.username}`);

    const link = code ? `${SITE_URL}/register?invite=${code}` : null;
    const mailed = approve
      ? await sendMail(app.email, 'You are in: make your Project Emberforge account',
        'Your application to Project Emberforge was approved.\n\n' +
          `Make your account here (the link is yours alone, works once and lasts ${INVITE_DAYS} days):\n${link}` +
          (reason ? `\n\nA note from the team: ${reason}` : ''),
        mailHtml('Welcome to the realm', [
          'Your application to Project Emberforge was <b>approved</b>.',
          `Make your account with the button below. The link is yours alone: it works once, with this email, ` +
            `for ${INVITE_DAYS} days.`,
          ...(reason ? [`A note from the team: ${esc(reason)}`] : []),
        ], { href: link, label: 'Create your account' })).catch(() => false)
      : await sendMail(app.email, 'Your Project Emberforge application',
        `Thanks for applying to Project Emberforge. This time, the team did not approve it.\n\nWhy: ${reason}`,
        mailHtml('About your application', [
          'Thanks for applying to Project Emberforge. This time, the team did not approve it.',
          `<b>Why:</b> ${esc(reason)}`,
        ])).catch(() => false);
    return { ok: true, mailed: !!mailed, link };
  },

  'POST /v1/register': async (req) => {
    const ip = clientIp(req);
    if (limited(`register:${ip}`, 10, 600)) throw new Fail(429, 'Too many tries. Wait a few minutes and try again.');
    const body = await readBody(req);
    const invite = String(body.invite || '').trim().toUpperCase();
    const username = String(body.username || '').trim().toUpperCase();
    const email = String(body.email || '').trim();
    const password = String(body.password || '');
    const displayName = String(body.displayName || '').trim() || username.charAt(0) + username.slice(1).toLowerCase();
    if (!NAME_RE.test(username)) throw new Fail(400, 'The account name must be 3 to 16 letters or numbers.');
    if (!validDisplay(displayName)) {
      throw new Fail(400, 'Display names are 3 to 24 letters or numbers, and may use single spaces, - or _.');
    }
    if (!EMAIL_RE.test(email) || email.length > 255) throw new Fail(400, 'Enter a valid email address.');
    if (!PASS_RE.test(password)) throw new Fail(400, PASS_RULE);
    if (password.toUpperCase() === username) throw new Fail(400, 'The password cannot be the account name.');

    const conn = await db.getConnection();
    try {
      await conn.beginTransaction();
      const [inv] = await conn.query('SELECT expires_at, used_by FROM titan_invite WHERE code = ? FOR UPDATE',
        [invite]);
      if (!inv.length) throw new Fail(400, 'This invite link is not valid.');
      if (inv[0].used_by !== null) throw new Fail(400, 'This invite link has already been used to make an account.');
      if (inv[0].expires_at <= now()) throw new Fail(400, 'This invite link has expired. Ask for a new one.');
      const bound = await inviteEmail(conn, invite);
      if (bound && bound !== email.toLowerCase()) {
        throw new Fail(400, 'This invite is for the email address that applied. Use that one.');
      }
      const [taken] = await conn.query('SELECT id FROM account WHERE username = ?', [username]);
      if (taken.length) throw new Fail(409, 'That account name is taken. Try another.');
      const mailUpper = email.toUpperCase();
      const [mail] = await conn.query('SELECT id FROM account WHERE email = ? OR reg_mail = ?', [mailUpper, mailUpper]);
      if (mail.length) throw new Fail(409, 'That email already has an account.');
      if (await displayNameTaken(conn, displayName)) throw new Fail(409, 'That display name is taken. Try another.');
      const { salt, verifier } = makeVerifier(username, password);
      const [made] = await conn.query(
        'INSERT INTO account (username, salt, verifier, email, reg_mail, expansion, last_ip) ' +
          'VALUES (?, ?, ?, ?, ?, 2, ?)',
        [username, salt, verifier, mailUpper, mailUpper, ip.length <= 15 ? ip : '0.0.0.0']);
      await conn.query('UPDATE titan_invite SET used_by = ?, used_at = ? WHERE code = ?',
        [made.insertId, now(), invite]);
      await conn.query('INSERT INTO titan_profile (account_id, display_name, changed_at) VALUES (?, ?, ?)',
        [made.insertId, displayName, now()]);
      await conn.commit();
      console.log(`register: ${username} (invite ${invite.slice(0, 4)}…) from ${ip}`);
      return { name: username, displayName };
    } catch (e) {
      await conn.rollback().catch(() => {});
      throw e;
    } finally {
      conn.release();
    }
  },
};

// ---------- The Emberforge Log ----------
// Reports the game records with /emberforge_log (src/combat_log.cpp) in acore_characters: titan_combat_logs (the
// report, compressed JSON) and titan_combat_log_owners (every account that was logging it). An owner sees theirs;
// a shared report (share_code) is seen by anyone with its link.
const LOG_COLUMNS = 'l.id, l.map_id AS map, l.kind, l.title, l.started, l.duration, l.segments, l.actors, l.bytes, ' +
  'l.share_code AS share';
const LOGS = `\`${CHAR_DB}\`.titan_combat_logs`;
const OWNERS = `\`${CHAR_DB}\`.titan_combat_log_owners`;

async function ownsLog(accountId, logId) {
  const [rows] = await db.query(`SELECT 1 FROM ${OWNERS} WHERE log_id = ? AND account_id = ? LIMIT 1`,
    [logId, accountId]);
  return rows.length > 0;
}

// The report is sent as stored (it is JSON already), wrapped with what the page needs; Caddy compresses it.
async function serveLog(req, res, origin, where, args, owned) {
  const [rows] = await db.query(
    `SELECT ${LOG_COLUMNS}, UNCOMPRESS(l.data) AS data FROM ${LOGS} l WHERE ${where}`, args);
  if (!rows.length || !rows[0].data) return send(res, 404, { error: 'That log is not there (or not yours).' }, origin);
  const { data, ...meta } = rows[0];
  if (!owned) meta.share = null;
  const headers = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' };
  if (origin && ORIGINS.includes(origin)) Object.assign(headers, { 'Access-Control-Allow-Origin': origin, Vary: 'Origin' });
  res.writeHead(200, headers);
  res.end(`{"log":${JSON.stringify({ ...meta, owned })},"report":${data.toString('utf8')}}`);
}

async function logRoute(req, res, url, origin) {
  const path = url.pathname.replace(/\/$/, '');
  let m;
  try {
    if (req.method === 'GET' && (m = /^\/v1\/logs\/shared\/([A-Za-z0-9_-]{8,16})$/.exec(path))) {
      if (limited(`shared-log:${clientIp(req)}`, 60, 60)) throw new Fail(429, 'Too many requests. Wait a minute.');
      return await serveLog(req, res, origin, 'l.share_code = ?', [m[1]], false);
    }
    if (!(m = /^\/v1\/logs\/(\d{1,10})(\/share|\/unshare|\/rename|\/delete)?$/.exec(path))) return false;
    const id = Number(m[1]);
    const acc = await sessionAccount(req);
    if (!(await ownsLog(acc.id, id))) throw new Fail(404, 'That log is not there (or not yours).');
    if (req.method === 'GET' && !m[2]) return await serveLog(req, res, origin, 'l.id = ?', [id], true);
    if (req.method !== 'POST' || !m[2]) throw new Fail(404, 'Not found.');
    if (limited(`log-change:${acc.id}`, 30, 600)) throw new Fail(429, 'Too many changes. Wait a few minutes.');
    if (m[2] === '/share') {
      const [rows] = await db.query(`SELECT share_code FROM ${LOGS} WHERE id = ?`, [id]);
      let share = rows.length ? rows[0].share_code : null;
      if (!share) {
        share = crypto.randomBytes(9).toString('base64url');
        await db.query(`UPDATE ${LOGS} SET share_code = ? WHERE id = ?`, [share, id]);
      }
      return send(res, 200, { share }, origin);
    }
    // Rename: the same rules as the game's (printable, no |, at most 48 characters).
    if (m[2] === '/rename') {
      const body = await readBody(req);
      const title = String(body.title || '').replace(/[\u0000-\u001f\u007f|]/g, '').trim().slice(0, 48).trim();
      if (!title) throw new Fail(400, 'Give the log a name.');
      await db.query(`UPDATE ${LOGS} SET title = ? WHERE id = ?`, [title, id]);
      return send(res, 200, { title }, origin);
    }
    if (m[2] === '/unshare') {
      await db.query(`UPDATE ${LOGS} SET share_code = NULL WHERE id = ?`, [id]);
      return send(res, 200, { share: null }, origin);
    }
    // Delete: the log leaves this account's list; it goes once no account has it.
    await db.query(`DELETE FROM ${OWNERS} WHERE log_id = ? AND account_id = ?`, [id, acc.id]);
    await db.query(`DELETE l FROM ${LOGS} l LEFT JOIN ${OWNERS} o ON o.log_id = l.id WHERE l.id = ? AND o.log_id IS NULL`,
      [id]);
    return send(res, 200, {}, origin);
  } catch (e) {
    if (!(e instanceof Fail)) console.error(`${req.method} ${path}:`, e);
    const error = e instanceof Fail ? e.message : 'The account server had a problem. Try again soon.';
    return send(res, e.status || 500, { error }, origin);
  }
}

// Anyone may see a staff profile picture (the forums will show them); other accounts' pictures are never served.
// The ?v= in the link changes with each new picture, so the old one can be cached for a long time.
async function serveAvatar(res, id) {
  try {
    const [rows] = await db.query('SELECT image, mime FROM titan_avatar WHERE account_id = ?', [id]);
    if (!rows.length || !(await isStaff(id))) {
      res.writeHead(404, { 'Content-Type': 'text/plain', 'Cache-Control': 'no-store' });
      return res.end('Not found');
    }
    res.writeHead(200, {
      'Content-Type': rows[0].mime,
      'Content-Length': rows[0].image.length,
      'Cache-Control': 'public, max-age=86400',
      'X-Content-Type-Options': 'nosniff',
      'Content-Security-Policy': "default-src 'none'",
      'Cross-Origin-Resource-Policy': 'cross-origin',
    });
    res.end(rows[0].image);
  } catch (e) {
    console.error('avatar:', e.message);
    res.writeHead(500, { 'Content-Type': 'text/plain' });
    res.end('Error');
  }
}

// Profile pictures are for staff only: any left on other accounts (uploaded before that, or staff who stepped
// down) are deleted at start and every hour.
function removeNonStaffAvatars() {
  db.query('DELETE FROM titan_avatar WHERE account_id NOT IN ' +
    '(SELECT id FROM account_access GROUP BY id HAVING MAX(gmlevel) >= ?)', [STAFF_LEVEL])
    .then(([r]) => r.affectedRows && console.log(`avatars: removed ${r.affectedRows} of non-staff accounts`))
    .catch((e) => console.error('avatars:', e.message));
}

// ---------- News in Discord ----------
// Every 5 minutes the website's newest posts (its /api/v1/news, the launcher's feed) are read, and each one not yet
// announced is posted to the Discord channel of DISCORD_NEWS_WEBHOOK (a channel webhook's URL), oldest first. The
// first check only marks what is already there, so turning it on doesn't repost old news.
const NEWS_WEBHOOK = process.env.DISCORD_NEWS_WEBHOOK || '';
const NEWS_COLOR = 0xe0a040;

async function announceNews() {
  let posts;
  try {
    const res = await fetch(`${SITE_URL}/api/v1/news`, { signal: AbortSignal.timeout(15000) });
    if (!res.ok) throw new Error(`news feed ${res.status}`);
    posts = await res.json();
  } catch (e) {
    return console.error('news:', e.message);
  }
  if (!Array.isArray(posts) || !posts.length) return;
  const [[{ known }]] = await db.query('SELECT COUNT(*) AS known FROM titan_news_announced');
  for (const post of [...posts].sort((a, b) => String(a.date).localeCompare(String(b.date)))) {
    if (typeof post.slug !== 'string' || !post.slug) continue;
    const [claim] = await db.query('INSERT IGNORE INTO titan_news_announced (slug, announced_at) VALUES (?, ?)',
      [post.slug.slice(0, 120), now()]);
    if (!claim.affectedRows || !known) continue;
    const embed = {
      title: String(post.title || '').slice(0, 256),
      url: post.url,
      description: String(post.excerpt || '').slice(0, 2000),
      color: NEWS_COLOR,
      footer: { text: String(post.kind || 'News') },
    };
    if (post.cover) embed.image = { url: post.cover };
    if (/^\d{4}-\d{2}-\d{2}/.test(post.date || '')) embed.timestamp = new Date(post.date).toISOString();
    try {
      const res = await fetch(NEWS_WEBHOOK, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: `New mail from the Forge! Read about it here: ${post.url}`, embeds: [embed],
          allowed_mentions: { parse: [] } }),
        signal: AbortSignal.timeout(15000),
      });
      if (!res.ok) throw new Error(`webhook ${res.status}`);
      console.log(`news: announced ${post.slug}`);
    } catch (e) {
      // Not announced: the next check tries again.
      await db.query('DELETE FROM titan_news_announced WHERE slug = ?', [post.slug.slice(0, 120)]).catch(() => {});
      console.error(`news: ${post.slug}:`, e.message);
    }
  }
}

function start() {
  http.createServer(async (req, res) => {
    const origin = req.headers.origin;
    if (req.method === 'OPTIONS') {
      const headers = {
        'Access-Control-Allow-Methods': 'GET, POST',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization',
        'Access-Control-Max-Age': '600',
      };
      if (origin && ORIGINS.includes(origin)) {
        Object.assign(headers, { 'Access-Control-Allow-Origin': origin, Vary: 'Origin' });
      }
      res.writeHead(204, headers);
      return res.end();
    }
    const url = new URL(req.url, 'http://localhost');
    const pic = req.method === 'GET' && /^\/v1\/avatar\/(\d{1,10})$/.exec(url.pathname);
    if (pic) return serveAvatar(res, Number(pic[1]));
    if (url.pathname.startsWith('/v1/logs/') && (await logRoute(req, res, url, origin)) !== false) return;
    const route = routes[`${req.method} ${url.pathname.replace(/\/$/, '')}`];
    if (!route) return send(res, 404, { error: 'Not found.' }, origin);
    try {
      send(res, 200, await route(req, url), origin);
    } catch (e) {
      if (!(e instanceof Fail)) console.error(`${req.method} ${url.pathname}:`, e);
      const error = e instanceof Fail ? e.message : 'The account server had a problem. Try again soon.';
      send(res, e.status || 500, { error }, origin);
    }
  }).listen(PORT, () => console.log(`accounts API on :${PORT}`));

  // Expired sign-ins and tickets go every hour.
  setInterval(() => {
    db.query('DELETE FROM titan_session WHERE expires_at < ?', [now()]).catch(() => {});
    db.query('DELETE FROM titan_launch_ticket WHERE expires_at < ?', [now()]).catch(() => {});
    db.query('DELETE FROM titan_password_reset WHERE expires_at < ?', [now()]).catch(() => {});
    removeNonStaffAvatars();
  }, 3600_000).unref();
  removeNonStaffAvatars();
  if (NEWS_WEBHOOK) {
    // Its table (data/sql/db-auth/titan_news_announced.sql) made here too: the announcer needn't wait for the
    // database update to have run.
    const ready = db.query('CREATE TABLE IF NOT EXISTS titan_news_announced (slug VARCHAR(120) NOT NULL, ' +
      'announced_at INT UNSIGNED NOT NULL, PRIMARY KEY (slug)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4');
    const check = () => ready.then(announceNews).catch((e) => console.error('news:', e.message));
    setInterval(check, 300_000).unref();
    check();
  }
}

if (require.main === module) start();
module.exports = { verifierFor, makeVerifier };
