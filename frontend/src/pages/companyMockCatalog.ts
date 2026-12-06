import type { CompanyMockCompany } from "../services/api/companyPrep";

export function mapCompanyMockCatalog(companies: CompanyMockCompany[]) {
  return companies.map(item => ({ id: item.id, name: item.name, logo: "🏢", duration: item.total_time_minutes, questionCount: item.rounds_count, difficulty: "medium", sections: ["Coding"], description: item.description, color: "cyber-blue", passingScore: item.passing_score }));
}
