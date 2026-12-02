// VS Code serve-web >=1.145.3 refuses its SameSite=Strict vscode-tkn cookie on
// requests started by another site, so a link clicked in Slack 403s on the
// redirect that strips ?tkn=. When serve-web accepted the link (it sets
// vscode-tkn only on authenticated responses), turn that redirect into a page
// that follows it from this origin. A wrong tkn still gets serve-web's 403.
function bounce(r) {
  if (r.variables.tkn_bounce !== '1' || r.status < 300 || r.status > 399) return;
  var loc = r.headersOut.Location;
  var cookies = r.headersOut['Set-Cookie'] || [];
  if (!loc || !cookies.some(function (c) { return c.indexOf('vscode-tkn=') === 0; })) return;
  r.status = 200;
  delete r.headersOut.Location;
  r.headersOut['Content-Type'] = 'text/html';
  r.headersOut['Cache-Control'] = 'no-store';
  r.headersOut.Refresh = '0; url=' + loc;
}

export default { bounce };
