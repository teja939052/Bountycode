import { requestWithRetry as request } from "./request.ts";
import type {
  InterviewStartResponse,
  InterviewResult,
  InterviewHistoryItem,
  BookingDetail,
  BookingSlot,
} from "./types.ts";

export const interviewApi = {
  startInterview(jobRole: string): Promise<InterviewStartResponse> {
    return this.startInterviewV2(jobRole);
  },

  startInterviewV2(
    jobRole: string,
    company = "general",
    interviewType = "mixed",
    difficulty = "medium",
  ): Promise<InterviewStartResponse> {
    const roundType = interviewType === "technical" ? "product" : "service";
    return request("/api/v1/interview-chat/start", {
      method: "POST",
      body: JSON.stringify({
        job_role: jobRole,
        company_target: company,
        round_type: roundType,
        difficulty,
      }),
    }).then((data) => ({
      interview_id: data.session_id,
      question: data.opener,
      question_type: interviewType,
      difficulty,
      company,
      company_style: data.briefing,
      tips: data.briefing,
      total_questions: data.max_turns,
    }));
  },

  submitAnswer(
    interviewId: string,
    question: string,
    answer: string,
  ): Promise<{
    question: string;
    score?: number;
    feedback: string;
    is_follow_up?: boolean;
    next_question?: string;
    finished?: boolean;
  }> {
    return request(`/api/v1/interview-chat/${interviewId}/turn`, {
      method: "POST",
      body: JSON.stringify({ message: answer }),
    }).then((data) => ({
      question: data.reply,
      feedback: "Answer recorded. Finish the interview to receive the evaluation.",
      finished: false,
    }));
  },

  async getInterviewResult(interviewId: string): Promise<InterviewResult> {
    const data = await request(`/api/v1/interview-chat/${interviewId}`);
    const session = data.session;
    const report = session.report || {};
    const finalScore = Number(session.final_score || 0);
    return {
      interview_id: session.id,
      job_role: session.job_role,
      company: session.company_target,
      overall_score: Math.round((finalScore / 10) * 10) / 10,
      score_breakdown: Object.fromEntries(
        Object.entries(report.breakdown || {}).map(([key, value]) => [
          key,
          Math.round((Number(value) / 10) * 10) / 10,
        ]),
      ),
      strength_areas: report.strengths || [],
      improvement_areas: report.improvements || [],
      diagnosis: report.diagnosis || [],
      degraded: Boolean(report.degraded),
      evaluation_evidence: report.evaluation_evidence,
      transcript: session.messages || [],
      questions: [],
    };
  },

  async getInterviewHistory(): Promise<InterviewHistoryItem[]> {
    const rows = await request("/api/v1/interview-chat/history");
    return rows.map((row) => ({
      ...row,
      interview_id: row.id,
      interview_type: row.round_type,
      overall_score: row.score == null ? undefined : Math.round((Number(row.score) / 10) * 10) / 10,
    }));
  },
};

export const bookingApi = {
  bookInterview(
    data: Record<string, unknown>,
  ): Promise<{ booking_id: string; status: string }> {
    return request("/api/v1/interview-booking/book", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  getUpcomingBookings(): Promise<BookingDetail[]> {
    return request("/api/v1/interview-booking/upcoming");
  },

  getBookingHistory(
    page = 1,
    limit = 20,
    status: string | null = null,
  ): Promise<{
    bookings: BookingDetail[];
    total: number;
    page: number;
    pages: number;
  }> {
    let url = `/api/v1/interview-booking/history?page=${page}&limit=${limit}`;
    if (status) {
      url += `&status=${status}`;
    }
    return request(url);
  },

  getBookingDetail(bookingId: string): Promise<BookingDetail> {
    return request(`/api/v1/interview-booking/${bookingId}`);
  },

  startBooking(
    bookingId: string,
  ): Promise<{ session_id?: string; started?: boolean }> {
    return request(`/api/v1/interview-booking/${bookingId}/start`, {
      method: "POST",
    });
  },

  submitBookingAnswers(
    bookingId: string,
    answers: Record<string, unknown>,
  ): Promise<{ submitted?: boolean; message?: string }> {
    return request(`/api/v1/interview-booking/${bookingId}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
  },

  cancelBooking(
    bookingId: string,
    reason: string | null = null,
  ): Promise<{ canceled?: boolean }> {
    return request(`/api/v1/interview-booking/${bookingId}/cancel`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    });
  },

  getAvailableSlots(
    date: string,
    type: string | null = null,
  ): Promise<BookingSlot[]> {
    let url = `/api/v1/interview-booking/available-slots?date=${date}`;
    if (type) {
      url += `&type=${type}`;
    }
    return request(url);
  },

  getBookingStats(): Promise<Record<string, unknown>> {
    return request("/api/v1/interview-booking/stats");
  },

  markNoShow(bookingId: string): Promise<{ marked?: boolean }> {
    return request(`/api/v1/interview-booking/${bookingId}/no-show`, {
      method: "POST",
    });
  },
};
