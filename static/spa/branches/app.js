import{createApp as o}from"/static/base/melodiJS/index.js";import{store as d}from"./store.js";import{router as c}from"./router.js";function r(){const s=document.getElementById("melodi-branches-i18n");if(!s)return{};try{return JSON.parse(s.textContent||"{}")}catch{return{}}}function b(s,t){const l=window._url;if(typeof l=="function")return l("icons",t?{name:s,fill:t}:{name:s});const a=new URLSearchParams({name:s});return t&&a.set("fill",t),`/static_base_icons?${a.toString()}`}function n(){if(!document.getElementById("melodi-branches-app"))return;const t=r();let l=null;const a=o({store:d,router:c,data(){return{labels:t,modalType:null,editingId:null,brForm:{code:"",name:"",category_id:"",country_code:"CMR",currency_code:"XAF",phone:"",email:"",address:"",is_headquarters:!1,is_active:!0},catForm:{code:"",name:"",description:"",is_active:!0},asgForm:{user_id:"",branch_id:"",role_label:"",is_default:!1}}},computed:{newBtnLabel(){const e=this.$store.state.activeTab;return e==="categories"?this.labels.newCategory||"Nouvelle cat\xE9gorie":e==="assignments"?this.labels.newAssignment||"Nouveau rattachement":this.labels.newBranch||"Nouvelle agence"}},template:`
      <div>
        <div class="d-flex flex-column flex-md-row justify-content-between align-items-stretch align-items-md-center gap-3 mb-3">
          <div>
            <h1 class="h4 fw-bold mb-1">[[ labels.title ]]</h1>
            <p class="text-muted small mb-0">[[ labels.subtitle ]]</p>
          </div>
          <div class="d-flex flex-column flex-sm-row gap-2">
            <button type="button" class="ds-btn ds-btn-outline ds-btn-sm" :disabled="$store.state.seeding" @click="onSeed">
              <img :src="icon('auto_fix_high')" alt="" width="16" height="16">
              <span>[[ labels.seedDefaults ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-secondary ds-btn-sm" :disabled="$store.state.loading" @click="$store.dispatch('fetchAll')">
              <img :src="icon('refresh')" alt="" width="16" height="16">
              <span>[[ labels.refresh ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-primary ds-btn-sm" @click="openNewModal">
              <img :src="icon('add', 'white')" alt="" width="16" height="16">
              <span>[[ newBtnLabel ]]</span>
            </button>
          </div>
        </div>

        <div v-if="$store.state.error" class="ds-alert ds-alert-danger mb-3 d-flex justify-content-between align-items-center">
          <span>[[ $store.state.error ]]</span>
          <button type="button" class="ds-close-btn" @click="$store.commit('SET_ERROR', null)">\u2715</button>
        </div>

        <!-- KPIs -->
        <div class="row g-2 g-md-3 mb-3">
          <div class="col-6 col-md-3">
            <div class="br-kpi-card">
              <div class="br-kpi-icon"><img :src="icon('store', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="br-kpi-value">[[ $store.state.stats.branches ]]</div>
                <div class="br-kpi-label">[[ labels.kpiBranches ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="br-kpi-card">
              <div class="br-kpi-icon"><img :src="icon('check_circle', '#10b981')" alt="" width="20" height="20"></div>
              <div>
                <div class="br-kpi-value">[[ $store.state.stats.active_branches ]]</div>
                <div class="br-kpi-label">[[ labels.kpiActive ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="br-kpi-card">
              <div class="br-kpi-icon"><img :src="icon('category', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="br-kpi-value">[[ $store.state.stats.categories ]]</div>
                <div class="br-kpi-label">[[ labels.kpiCategories ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="br-kpi-card">
              <div class="br-kpi-icon"><img :src="icon('badge', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="br-kpi-value">[[ $store.state.stats.assignments ]]</div>
                <div class="br-kpi-label">[[ labels.kpiAssignments ]]</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Onglets -->
        <div class="ds-card p-3 mb-3">
          <div class="br-tabs-scroll mb-3">
            <button type="button" class="ds-btn ds-btn-sm br-tab-btn" :class="$store.state.activeTab === 'branches' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('branches')">[[ labels.tabBranches ]]</button>
            <button type="button" class="ds-btn ds-btn-sm br-tab-btn" :class="$store.state.activeTab === 'categories' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('categories')">[[ labels.tabCategories ]]</button>
            <button type="button" class="ds-btn ds-btn-sm br-tab-btn" :class="$store.state.activeTab === 'assignments' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('assignments')">[[ labels.tabAssignments ]]</button>
          </div>
          <div v-if="$store.state.activeTab === 'branches'">
            <input type="search" class="ds-input w-100" :value="$store.state.search" :placeholder="labels.searchPlaceholder" @input="onSearch($event.target.value)" />
          </div>
        </div>

        <div v-if="$store.state.loading" class="ds-card p-3">
          <div class="ds-skeleton-line mb-2" style="height: 44px;"></div>
          <div class="ds-skeleton-line" style="height: 44px;"></div>
        </div>

        <!-- AGENCES -->
        <div v-else-if="$store.state.activeTab === 'branches'">
          <div v-if="$store.state.branches.length === 0" class="ds-card p-4 text-center">
            <h2 class="h6 fw-bold mb-1">[[ labels.emptyTitle ]]</h2>
            <p class="text-muted small mb-0">[[ labels.emptyDesc ]]</p>
          </div>
          <div v-else class="ds-card p-0 overflow-hidden">
            <div class="table-responsive">
              <table class="ds-table w-100 mb-0">
                <thead>
                  <tr>
                    <th>[[ labels.colCode ]]</th>
                    <th>[[ labels.colName ]]</th>
                    <th class="d-none d-sm-table-cell">[[ labels.colCategory ]]</th>
                    <th class="d-none d-md-table-cell">[[ labels.colLocation ]]</th>
                    <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                    <th>[[ labels.colStatus ]]</th>
                    <th class="text-end">[[ labels.colActions ]]</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="b in $store.state.branches" :key="b.id">
                    <td>
                      <span class="ds-badge ds-badge-neutral br-code-chip">[[ b.code ]]</span>
                      <span v-if="b.is_headquarters" class="ds-badge ds-badge-primary ms-1">[[ labels.badgeHq ]]</span>
                    </td>
                    <td class="fw-semibold">[[ b.name ]]</td>
                    <td class="d-none d-sm-table-cell">[[ b.category_name || '\u2014' ]]</td>
                    <td class="d-none d-md-table-cell">[[ b.country_code || '\u2014' ]] [[ b.currency_code ? '(' + b.currency_code + ')' : '' ]]</td>
                    <td class="d-none d-md-table-cell"><span class="ds-badge ds-badge-info ds-badge-pill">[[ b.source_module ]]</span></td>
                    <td>
                      <span class="ds-badge ds-badge-pill" :class="b.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                        [[ b.is_active ? labels.statusActive : labels.statusInactive ]]
                      </span>
                    </td>
                    <td class="text-end text-nowrap">
                      <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditBranch(b)"><img :src="icon('edit')" alt="" width="16" height="16"></button>
                      <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete('branches', b.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <!-- CAT\xC9GORIES -->
        <div v-else-if="$store.state.activeTab === 'categories'" class="ds-card p-0 overflow-hidden">
          <div class="table-responsive">
            <table class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colCode ]]</th>
                  <th>[[ labels.colName ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="c in $store.state.categories" :key="c.id">
                  <td><span class="ds-badge ds-badge-neutral br-code-chip">[[ c.code ]]</span></td>
                  <td class="fw-semibold">[[ c.name ]]</td>
                  <td class="d-none d-md-table-cell"><span class="ds-badge ds-badge-info ds-badge-pill">[[ c.source_module ]]</span></td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditCategory(c)"><img :src="icon('edit')" alt="" width="16" height="16"></button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete('categories', c.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- RATTACHEMENTS -->
        <div v-else class="ds-card p-0 overflow-hidden">
          <div class="table-responsive">
            <table class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colUser ]]</th>
                  <th>[[ labels.colBranch ]]</th>
                  <th>[[ labels.colRole ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="a in $store.state.assignments" :key="a.id">
                  <td><span class="ds-badge ds-badge-neutral br-code-chip">[[ a.user_id ]]</span></td>
                  <td class="fw-semibold">[[ a.branch_name || a.branch_id ]]</td>
                  <td>[[ a.role_label || '\u2014' ]]</td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete('assignments', a.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- MODALE -->
        <div v-if="modalType" class="br-modal-backdrop" @click.self="modalType = null">
          <div class="br-modal-dialog">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="h5 fw-bold mb-0">[[ editingId ? labels.edit : newBtnLabel ]]</h2>
              <button type="button" class="ds-close-btn" @click="modalType = null">\u2715</button>
            </div>

            <form v-if="modalType === 'branches'" @submit.prevent="submitBranch" class="row g-3">
              <div class="col-12 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldCode ]] *</label>
                <input type="text" class="ds-input w-100" v-model="brForm.code" required />
              </div>
              <div class="col-12 col-sm-8">
                <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="brForm.name" required />
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldCategory ]]</label>
                <select class="ds-input w-100" v-model="brForm.category_id">
                  <option value="">--</option>
                  <option v-for="c in $store.state.categories" :key="c.id" :value="c.id">[[ c.name ]]</option>
                </select>
              </div>
              <div class="col-6 col-sm-3">
                <label class="ds-label mb-1">[[ labels.fieldCountry ]]</label>
                <input type="text" maxlength="3" class="ds-input w-100" v-model="brForm.country_code" />
              </div>
              <div class="col-6 col-sm-3">
                <label class="ds-label mb-1">[[ labels.fieldCurrency ]]</label>
                <input type="text" maxlength="3" class="ds-input w-100" v-model="brForm.currency_code" />
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldPhone ]]</label>
                <input type="text" class="ds-input w-100" v-model="brForm.phone" />
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldEmail ]]</label>
                <input type="email" class="ds-input w-100" v-model="brForm.email" />
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldAddress ]]</label>
                <textarea class="ds-input w-100" rows="2" v-model="brForm.address"></textarea>
              </div>
              <div class="col-12 d-flex flex-wrap gap-3">
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="brForm.is_headquarters" /> [[ labels.fieldHq ]]</label>
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="brForm.is_active" /> [[ labels.fieldActive ]]</label>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>

            <form v-else-if="modalType === 'categories'" @submit.prevent="submitCategory" class="row g-3">
              <div class="col-12 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldCode ]] *</label>
                <input type="text" class="ds-input w-100" v-model="catForm.code" required />
              </div>
              <div class="col-12 col-sm-8">
                <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="catForm.name" required />
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldDescription ]]</label>
                <textarea class="ds-input w-100" rows="2" v-model="catForm.description"></textarea>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>

            <form v-else @submit.prevent="submitAssignment" class="row g-3">
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldUserId ]] *</label>
                <input type="text" class="ds-input w-100" v-model="asgForm.user_id" required />
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldBranch ]] *</label>
                <select class="ds-input w-100" v-model="asgForm.branch_id" required>
                  <option value="">--</option>
                  <option v-for="b in $store.state.branches" :key="b.id" :value="b.id">[[ b.name ]] ([[ b.code ]])</option>
                </select>
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldRole ]]</label>
                <input type="text" class="ds-input w-100" v-model="asgForm.role_label" />
              </div>
              <div class="col-12">
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="asgForm.is_default" /> [[ labels.fieldDefault ]]</label>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    `,methods:{icon(e,i){return b(e,i)},setTab(e){this.$store.commit("SET_TAB",e),this.$router.push("/"+e)},onSearch(e){this.$store.commit("SET_SEARCH",e),l&&clearTimeout(l),l=setTimeout(()=>this.$store.dispatch("fetchAll"),250)},openNewModal(){this.editingId=null;const e=this.$store.state.activeTab;e==="categories"?(this.catForm={code:"",name:"",description:"",is_active:!0},this.modalType="categories"):e==="assignments"?(this.asgForm={user_id:"",branch_id:"",role_label:"",is_default:!1},this.modalType="assignments"):(this.brForm={code:"",name:"",category_id:"",country_code:"CMR",currency_code:"XAF",phone:"",email:"",address:"",is_headquarters:!1,is_active:!0},this.modalType="branches")},openEditBranch(e){this.editingId=e.id,this.brForm={code:e.code,name:e.name,category_id:e.category_id||"",country_code:e.country_code||"",currency_code:e.currency_code||"",phone:e.phone||"",email:e.email||"",address:e.address||"",is_headquarters:!!e.is_headquarters,is_active:e.is_active!==!1},this.modalType="branches"},openEditCategory(e){this.editingId=e.id,this.catForm={code:e.code,name:e.name,description:e.description||"",is_active:e.is_active!==!1},this.modalType="categories"},async submitBranch(){await this.$store.dispatch("saveEntity",{type:"branches",id:this.editingId,payload:this.brForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async submitCategory(){await this.$store.dispatch("saveEntity",{type:"categories",id:this.editingId,payload:this.catForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async submitAssignment(){await this.$store.dispatch("saveEntity",{type:"assignments",id:null,payload:this.asgForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async onDelete(e,i){window.confirm(this.labels.deleteConfirm||"Confirmer ?")&&await this.$store.dispatch("deleteEntity",{type:e,id:i,successMessage:this.labels.deletedSuccess})},async onSeed(){window.confirm(this.labels.seedConfirm||"Initialiser ?")&&await this.$store.dispatch("seedDefaults",this.labels.seedSuccess)}},mounted(){const e=(window.location.hash||"").replace(/^#\/?/,"").split("?")[0];["branches","categories","assignments"].includes(e)&&this.$store.commit("SET_TAB",e),this.$store.dispatch("fetchAll")}});a.use(d),a.use(c),a.mount("#melodi-branches-app")}document.readyState==="loading"?document.addEventListener("DOMContentLoaded",n):n();
//# sourceMappingURL=app.js.map
