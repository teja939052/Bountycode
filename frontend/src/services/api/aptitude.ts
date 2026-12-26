import { requestWithRetry as request } from "./request.ts";
import type { AptitudeCategory, TestSession, TestResult } from "./types.ts";

export const aptitudeApi = {
  async getCategories(): Promise<{ categories: AptitudeCategory[] }> {
    const data = await request<any>("/api/v1/aptitude-tests/categories");
    return {
      categories: Object.entries(data.categories || {}).map(([id, category]: [string, any]) => ({
        id,
        name: category.name || id,
        description: category.description || "",
      })),
    };
  },

  startTest(
    category: string,
    difficulty = "medium",
    questionCount = 20,
  ): Promise<TestSession> {
    const config = questionCount <= 5 ? "quick" : questionCount <= 15 ? "standard" : questionCount <= 25 ? "advanced" : "mock";
    const params = new URLSearchParams({ category, difficulty, config });
    return request<any>(`/api/v1/aptitude-tests/start?${params.toString()}`, { method: "POST" }).then((data) => ({
      ...data,
      difficulty,
      start_time: new Date().toISOString(),
      end_time: data.ends_at,
      time_limit: Number(data.time_limit_minutes || 0) * 60,
      questions: (data.questions || []).map((question: any) => ({
        ...question,
        correct_answer: undefined,
      })),
    }));
  },

  submitAnswer(
    testId: string,
    questionIndex: number,
    answer: number | string,
  ): Promise<{ correct: boolean; score?: number; feedback?: string }> {
    const params = new URLSearchParams({
      question_index: String(questionIndex),
      answer: String(answer),
    });
    return request<any>(`/api/v1/aptitude-tests/${encodeURIComponent(testId)}/answer?${params.toString()}`).then((data) => ({
      ...data,
      correct: Boolean(data.is_correct),
      feedback: data.explanation,
    }));
  },

  async completeTest(testId: string, _timeTaken = 0, _answers: Record<string, number | string> = {}, _category = "", _questions: Array<Record<string, unknown>> = []): Promise<TestResult> {
    const data = await request<any>(`/api/v1/aptitude-tests/${encodeURIComponent(testId)}/complete`, { method: "POST" });
    return {
      ...data,
      total: Number(data.total_questions || 0),
      percentage: Number(data.score || 0),
      wrong_answers: Math.max(0, Number(data.total_questions || 0) - Number(data.correct_answers || 0)),
    };
  },

  async getHistory(): Promise<TestResult[]> {
    const data = await request<any>("/api/v1/aptitude-tests/history");
    return Array.isArray(data.tests) ? data.tests.map((test: any) => ({
      ...test,
      total: Number(test.total_questions || 0),
      percentage: Number(test.score || 0),
      wrong_answers: Math.max(0, Number(test.total_questions || 0) - Number(test.correct_answers || 0)),
    })) : [];
  },

  async getResult(testId: string): Promise<TestResult> {
    const result = (await this.getHistory()).find((test) => test.test_id === testId);
    if (!result) throw new Error("Aptitude test result not found");
    return result;
  },

  getStats() {
    return request("/api/v1/aptitude-tests/stats");
  },
};
