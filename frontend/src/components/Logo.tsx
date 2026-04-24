export function Logo({ size = 32 }: { size?: number }) {
  return (
    <div
      className="flex items-center justify-center rounded-lg bg-gradient-to-br from-primary to-primary/70 font-extrabold text-white"
      style={{ width: size, height: size, fontSize: size * 0.5 }}
    >
      M
    </div>
  );
}
