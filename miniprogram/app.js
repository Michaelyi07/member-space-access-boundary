// Fictional access-boundary engine; mirrors app/boundary.py contract.
const PAGES = {"home": "pages/home/index", "event_list": "pages/event/list", "public_event_detail": "pages/event/detail", "member_event_detail": "pages/event/member-detail", "demand_square": "pages/demand/square", "demand_detail": "pages/demand/detail", "member_directory": "pages/member/directory", "concierge_chat": "pages/concierge/chat", "auth": "pages/auth/index", "denied": "pages/denied/index"};
const PUBLIC = ['home','event_list','public_event_detail','demand_square','demand_detail'];
const IDENTITIES = ['guest','unverified','verified'];
function decide(entry, identity) {
  if (!PAGES[entry] || IDENTITIES.indexOf(identity) < 0)
    return {outcome:'denied', path:PAGES.denied, api_status:403, contact_visible:false};
  if (PUBLIC.indexOf(entry) >= 0)
    return {outcome:'visible', path:PAGES[entry], api_status:200,
            contact_visible:(entry==='demand_detail' && identity==='verified')};
  if (identity === 'verified')
    return {outcome:'visible', path:PAGES[entry], api_status:200, contact_visible:false};
  if (identity === 'guest')
    return {outcome:'auth_redirect', path:PAGES.auth, api_status:401, contact_visible:false};
  if (entry === 'member_directory')
    return {outcome:'denied', path:PAGES.denied, api_status:403, contact_visible:false};
  return {outcome:'auth_redirect', path:PAGES.auth, api_status:403, contact_visible:false};
}
function authReturn(entry, carried, authenticated) {
  carried = carried || {};
  if (!authenticated || !PAGES[entry] || entry==='auth' || entry==='denied')
    return {path:PAGES.denied, query:{}, returned:false};
  if (carried.redirect !== PAGES[entry])
    return {path:PAGES.denied, query:{}, returned:false};
  const q = {};
  Object.keys(carried).forEach(k => { if (k!=='redirect' && k!=='from_auth') q[k]=carried[k]; });
  return {path:PAGES[entry], query:q, returned:true};
}
App({globalData:{identity:'guest', PAGES:PAGES}, boundary:{PAGES:PAGES, decide:decide, authReturn:authReturn}});
