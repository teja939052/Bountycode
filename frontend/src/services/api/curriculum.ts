import { requestWithRetry as request } from "./request.ts";

export type CurriculumCatalogResponse = {
  topics: Array<{
    id: string;
    topic: string;
    domain: string;
    activities: Array<{
      ref: string;
      kind: string;
      id: string;
      title: string;
      description: string;
      domain: string;
    }>;
  }>;
  domains: string[];
  models: number;
  workshops: number;
  scenarios: number;
  projects: Array<{ id: string; title: string; goal: string }>;
  interviews: Array<{ id: string; title: string }>;
  code: any[];
  companies: any[];
  practice_only: boolean;
};

export type CurriculumStartResponse = {
  session: string;
  selection: string;
  phase: string;
  message: string;
  revision: number;
  [key: string]: any;
};

export type CurriculumViewResponse = {
  session: string;
  selection: string;
  revision: number;
  mode: string;
  phase: string;
  practice_only: boolean;
  [key: string]: any;
};

export type CurriculumActionResponse = {
  session: string;
  phase: string;
  message: string;
  revision: number;
  [key: string]: any;
};

export const curriculumApi = {
  // Existing catalog metadata endpoints; distinct from owned runtime sessions.
  getMeta: () => request("/api/v1/curriculum/meta"),
  getStats: () => request("/api/v1/curriculum/stats"),
  listPhases: () => request("/api/v1/curriculum/phases"),
  listRoles: () => request("/api/v1/curriculum/roles"),
  getRoleDetail: (roleId:string) => request("/api/v1/curriculum/roles/"+encodeURIComponent(roleId)),
  getRolePhase: (roleId:string,phaseId:string) => request("/api/v1/curriculum/roles/"+encodeURIComponent(roleId)+"/phase/"+encodeURIComponent(phaseId)),
  listModules: (filters:Record<string,unknown>={}) => {
    const q=new URLSearchParams();
    for(const k of ["phase","topic","difficulty"])if(typeof filters[k]==="string"&&filters[k])q.set(k,String(filters[k]));
    return request("/api/v1/curriculum/modules?"+q.toString());
  },
  getModuleDetail: (id:string) => request("/api/v1/curriculum/modules/"+encodeURIComponent(id)),
  listCompanies: () => request("/api/v1/curriculum/companies"),
  getCompanyDetail: (id:string) => request("/api/v1/curriculum/companies/"+encodeURIComponent(id)),
  getCurriculumPath: (roleId:string,company?:string|null) => {
    const q=new URLSearchParams({role_id:roleId});if(company)q.set("company",company);
    return request("/api/v1/curriculum/path?"+q.toString());
  },
  /** List curriculum topics with their activities (public metadata only). */
  catalog: () =>
    request<CurriculumCatalogResponse>("/api/v1/learning-studio/curriculum/catalog", {
      method: "GET",
    }),

  /** Start a new curriculum journey session for the authenticated user. */
  start: (body: { selection: string }) =>
    request<CurriculumStartResponse>("/api/v1/learning-studio/curriculum/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  /** View a curriculum session state (read-only). */
  view: (body: { session: string }) =>
    request<CurriculumViewResponse>("/api/v1/learning-studio/curriculum/view", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),

  /** Process a curriculum journey action. */
  action: (body: {
    session: string;
    action: string;
    value: Record<string, unknown>;
    idempotency_key: string;
  }) =>
    request<CurriculumActionResponse>("/api/v1/learning-studio/curriculum/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
};
