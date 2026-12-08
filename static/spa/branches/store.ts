// @ts-nocheck
import { MelodiStore } from '/static/base/melodiJS/index.js';

const API_BASE = '/api/melodi_branches';

function unwrapData(res: any, fallback: any = []): any {
  if (!res) return fallback;
  if (typeof res === 'object' && 'data' in res && res.data !== undefined) return res.data;
  return res;
}

function extractError(err: any, fallback: string): string {
  return err?.data?.error?.message || err?.response?.error?.message || err?.message || fallback;
}

export const store = new MelodiStore({
  state: {
    activeTab: 'branches', // branches | categories | assignments
    stats: { branches: 0, active_branches: 0, categories: 0, assignments: 0 },
    branches: [] as any[],
    categories: [] as any[],
    assignments: [] as any[],
    search: '',
    loading: false,
    saving: false,
    seeding: false,
    error: null as string | null,
  },

  mutations: {
    SET_TAB(state, tab: string) {
      state.activeTab = ['branches', 'categories', 'assignments'].includes(tab) ? tab : 'branches';
    },
    SET_STATS(state, stats: any) {
      state.stats = {
        branches: Number(stats?.branches || 0),
        active_branches: Number(stats?.active_branches || 0),
        categories: Number(stats?.categories || 0),
        assignments: Number(stats?.assignments || 0),
      };
    },
    SET_BRANCHES(state, items: any[]) {
      state.branches = Array.isArray(items) ? items : [];
    },
    SET_CATEGORIES(state, items: any[]) {
      state.categories = Array.isArray(items) ? items : [];
    },
    SET_ASSIGNMENTS(state, items: any[]) {
      state.assignments = Array.isArray(items) ? items : [];
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
    },
    SET_LOADING(state, flag: boolean) {
      state.loading = Boolean(flag);
    },
    SET_SAVING(state, flag: boolean) {
      state.saving = Boolean(flag);
    },
    SET_SEEDING(state, flag: boolean) {
      state.seeding = Boolean(flag);
    },
    SET_ERROR(state, err: string | null) {
      state.error = err;
    },
  },

  actions: {
    async fetchAll({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      commit('SET_ERROR', null);
      try {
        const params = new URLSearchParams({ limit: '200' });
        if (state.search.trim()) params.set('search', state.search.trim());
        const [statsRes, brRes, catRes, asgRes] = await Promise.all([
          api.get(`${API_BASE}/stats`, { notifyOnError: false }),
          api.get(`${API_BASE}/branches?${params.toString()}`, { notifyOnError: false }),
          api.get(`${API_BASE}/categories?limit=200`, { notifyOnError: false }),
          api.get(`${API_BASE}/assignments?limit=200`, { notifyOnError: false }),
        ]);
        commit('SET_STATS', unwrapData(statsRes, {}));
        commit('SET_BRANCHES', unwrapData(brRes, []));
        commit('SET_CATEGORIES', unwrapData(catRes, []));
        commit('SET_ASSIGNMENTS', unwrapData(asgRes, []));
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des agences.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async saveEntity({ commit, dispatch }: any, { type, id, payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        const base = `${API_BASE}/${type}`;
        if (id) {
          await api.put(`${base}/${encodeURIComponent(String(id))}`, payload, { notifyOnSuccess: successMessage });
        } else {
          await api.post(base, payload, { notifyOnSuccess: successMessage });
        }
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteEntity({ commit, dispatch }: any, { type, id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/${type}/${encodeURIComponent(String(id))}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async seedDefaults({ commit, dispatch }: any, successMessage: string) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_SEEDING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/seed`, {}, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Initialisation impossible.'));
      } finally {
        commit('SET_SEEDING', false);
      }
    },
  },
});
