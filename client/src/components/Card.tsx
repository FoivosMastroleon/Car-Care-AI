import type { ReactNode } from "react";

type Props = {
  children: ReactNode;
  className?: string;
  onClick?: () => void;
};

const Card = ({ children, className = "", onClick }: Props) => (
  <div onClick={onClick} className={`card ${onClick ? "card-interactive" : ""} ${className}`}>
    {children}
  </div>
);

export default Card;
