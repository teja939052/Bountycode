export const languages = ["C","C++","Python","Java"] as const;
export const examples: Record<(typeof languages)[number],string> = {
 C: "#include <stdio.h>\nint main(void) {\n  int sum = 0;\n  for (int i = 0; i < 4; i++) sum += i;\n  printf(\"%d\\n\", sum);\n  return 0;\n}",
 "C++": "#include <iostream>\nint main() {\n  int sum = 0;\n  for (int i = 0; i < 4; i++) sum += i;\n  std::cout << sum << '\\n';\n}",
 Python: "total = 0\nfor i in range(4):\n    total += i\nprint(total)",
 Java: "class Main {\n  public static void main(String[] args) {\n    int sum = 0;\n    for (int i = 0; i < 4; i++) sum += i;\n    System.out.println(sum);\n  }\n}"
};
export function sampleSession(minutes: number) {
 const total = Math.max(15, Math.min(90, Math.round(minutes / 15) * 15));
 const learn = Math.round(total * 0.5);
 const practice = Math.round(total * 0.3);
 return [
  {label:"Understand a concept",minutes:learn},
  {label:"Apply it in practice",minutes:practice},
  {label:"Review what you learned",minutes:total-learn-practice}
 ];
}
