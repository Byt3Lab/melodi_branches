// @ts-nocheck
import { MelodiRouter } from '/static/base/melodiJS/index.js';

const EmptyView = { template: '<div></div>' };

export const router = new MelodiRouter({
  mode: 'hash',
  routes: [
    { path: '/', name: 'branches-root', component: EmptyView },
    { path: '/branches', name: 'branches-list', component: EmptyView },
    { path: '/categories', name: 'branches-categories', component: EmptyView },
    { path: '/assignments', name: 'branches-assignments', component: EmptyView },
    { path: '*', name: 'branches-fallback', component: EmptyView },
  ],
});
