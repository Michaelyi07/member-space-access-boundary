const app = getApp();
Page({
  data: {title:"Authentication required", path:'pages/auth/index', entry:null, identity:'guest', decision:null},
  onLoad(query) {
    const identity = query.identity || 'guest';
    const entry = this.data.entry;
    const dec = {outcome:'auth_page',path:'pages/auth/index',api_status:200,contact_visible:false};
    this.setData({identity:identity, decision:dec, authQuery:query});
    // DECISION-ONLY RENDER: the boundary decision (path/outcome/status) is
    // exposed in page data for the automator assertion. The navigation itself
    // is asserted via decision.path; an in-page button performs the real
    // wx.redirectTo for the AC3 walk (tap_to_redirect), so automator's
    // reLaunch never races an automatic redirect.
  },
  onAuthTap() {
    const q = this.data.authQuery || {};
    // The auth page is not itself an entry; derive the original entry from the
    // redirect path carried in the query, then ask the engine for the return.
    const target = decodeURIComponent(q.redirect || '');
    let entry = null;
    const P = app.boundary.PAGES;
    for (const k in P) { if (P[k] === target) { entry = k; break; } }
    const r = app.boundary.authReturn(entry, Object.assign({}, q, {redirect: target}), true);
    this.setData({decision:{outcome:r.returned ? 'returned' : 'denied', path:r.path, api_status:r.returned ? 200 : 403, contact_visible:false, returned:r.returned, query:r.query}});
    if (r.returned) {
      const carried = Object.keys(r.query).filter(k => k !== 'identity').map(k => k + '=' + encodeURIComponent(r.query[k])).join('&');
      wx.reLaunch({url:'/' + r.path + '?identity=verified&from_auth=true' + (carried ? ('&' + carried) : '')});
    } else {
      wx.redirectTo({url:'/pages/denied/index?identity=verified'});
    }
  },
  onRestrictedTap() {
    const dec = this.data.decision;
    if (dec && dec.outcome === 'auth_redirect') {
      // Redirect target = the ORIGINAL entry page, not the auth page.
      const original = app.boundary.PAGES[this.data.entry];
      const redirect = encodeURIComponent(original);
      const aq = this.data.authQuery || {};
      const carried = Object.keys(aq).filter(k => k !== 'identity').map(k => k + '=' + encodeURIComponent(aq[k])).join('&');
      wx.redirectTo({url:'/pages/auth/index?redirect=' + redirect + '&identity=' + this.data.identity + '&from_auth=true' + (carried ? ('&' + carried) : '')});
    } else if (dec && dec.outcome === 'denied') {
      wx.redirectTo({url:'/pages/denied/index?identity='+this.data.identity});
    }
  }
});
