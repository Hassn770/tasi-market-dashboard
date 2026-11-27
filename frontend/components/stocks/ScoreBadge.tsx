import { ScoreRing } from "@/components/ui/ScoreRing";

interface ScoreBadgeProps {
  score: number;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const px = { sm: 30, md: 40, lg: 72 } as const;
const stroke = { sm: 3, md: 3.5, lg: 5 } as const;

export function ScoreBadge({ score, size = "md", className }: ScoreBadgeProps) {
  return <ScoreRing score={score} size={px[size]} stroke={stroke[size]} className={className} />;
}
