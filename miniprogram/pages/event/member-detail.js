const app = getApp();
Page({
  data: {title:"Member-only event detail", path:'pages/event/member-detail', entry:"member_event_detail", identity:'guest', decision:null},
  onLoad(query) {
    const identity = query.identity || 'guest';
    const entry = this.data.entry;
    const dec = entry ? app.boundary.decide(entry, identity) : {outcome:'visible',path:'pages/event/member-detail',api_status:200,contact_visible:false};
    this.setData({identity:identity, decision:dec, authQuery:query});
    // DECISION-ONLY RENDER: the boundary decision (path/outcome/status) is
    // exposed in page data for the automator assertion. The navigation itself
    // is asserted via decision.path; an in-page button performs the real
    // wx.redirectTo for the AC3 walk (tap_to_redirect), so automator's
    // reLaunch never races an automatic redirect.
  },
  onAuthTap() {
    const r = app.boundary.authReturn(this.data.entry, this.data.authQuery || {}, true);
    this.setData({decision:{outcome:'returned',path:r.path,api_status:200,contact_visible:false,returned:r.returned,query:r.query}});
    wx.reLaunch({url:'/'+r.path+'?identity=verified&from_auth=true'});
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
