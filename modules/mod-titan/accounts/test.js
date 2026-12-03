// Checks the API's SRP6 verifier against the Python one account.sh uses: run with `npm test`.
'use strict';
const assert = require('assert');
const { execFileSync } = require('child_process');
const { verifierFor } = require('./server');

const salt = Buffer.from('0102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f20', 'hex');
const py = execFileSync('python3', ['-c', `
import hashlib
N = int("894B645E89E1535BBDAD5B8B290650530801B18EBFBF5E8FAB3C82872A3E9BB7", 16)
salt = bytes.fromhex("${salt.toString('hex')}")
h1 = hashlib.sha1(b"TESTER:SECRETPASS").digest()
x = int.from_bytes(hashlib.sha1(salt + h1).digest(), "little")
print(pow(7, x, N).to_bytes(32, "little").hex())
`]).toString().trim();
assert.strictEqual(verifierFor('tester', 'SecretPass', salt).toString('hex'), py);
console.log('SRP6 verifier matches account.sh');
process.exit(0);
