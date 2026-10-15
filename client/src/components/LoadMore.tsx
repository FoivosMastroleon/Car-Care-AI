type Props = {
  shown: number;
  total: number;
  loading: boolean;
  onLoadMore: () => void;
};

const LoadMore = ({ shown, total, loading, onLoadMore }: Props) => {
  if (total === 0) return null;

  return (
    <div className="mt-4 flex flex-col items-center gap-2">
      <p className="text-xs text-muted">
        Showing {shown} of {total}
      </p>
      {shown < total && (
        <button onClick={onLoadMore} disabled={loading} className="btn btn-secondary btn-sm">
          {loading ? "Loading..." : "Load more"}
        </button>
      )}
    </div>
  );
};

export default LoadMore;
