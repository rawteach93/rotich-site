// Swap the contact-address placeholders in the built site for the real addresses.
// They come from SITE_EMAILS (two addresses, comma-separated) in the Vercel project's environment variables,
// so they are never stored in the repository. Without it, the address blocks are left out and the site still builds.
// Run by Vercel as the build command: node tools/inject.js public
const fs = require('fs');
const path = require('path');

const dir = path.resolve(process.argv[2] || 'public');
const emails = (process.env.SITE_EMAILS || '').split(',').map((s) => s.trim()).filter(Boolean);
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
const files = walk(dir).filter((f) => /\.(html|js)$/.test(f));

let changed = 0;
for (const f of files) {
  let s = fs.readFileSync(f, 'utf8');
  if (!s.includes('{{EMAIL_')) continue;
  if (emails.length >= 2) {
    s = s.replaceAll('{{EMAIL_1}}', emails[0]).replaceAll('{{EMAIL_2}}', emails[1]);
  } else {
    s = s.replace(/<!--email-->[\s\S]*?<!--\/email-->/g, '');
    s = s.replace(/"email":\s*\[\s*"mailto:\{\{EMAIL_1\}\}",\s*"mailto:\{\{EMAIL_2\}\}"\s*\],?\s*/g, '');
    s = s.replace(/"email":\s*"\{\{EMAIL_1\}\}"/g, '"email":""');
  }
  fs.writeFileSync(f, s);
  changed++;
}
const left = files.filter((f) => fs.readFileSync(f, 'utf8').includes('{{EMAIL_'));
if (left.length) {
  console.error('Placeholders left in: ' + left.join(', '));
  process.exit(1);
}
console.log(emails.length >= 2 ? `Contact addresses added to ${changed} files.` : `SITE_EMAILS not set: address blocks left out of ${changed} files.`);
