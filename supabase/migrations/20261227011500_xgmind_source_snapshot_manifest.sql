-- XGMind source snapshot provenance manifest.
-- The match snapshot table is append-only; this companion table maps each immutable
-- source SHA-256 to the Git commit/blob that produced it without rewriting history.

ALTER TABLE public.xgmind_public_archive_match_xg
  ADD COLUMN IF NOT EXISTS source_git_commit_sha text;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'xgmind_public_archive_match_xg_source_git_blob_sha_format'
      AND conrelid = 'public.xgmind_public_archive_match_xg'::regclass
  ) THEN
    ALTER TABLE public.xgmind_public_archive_match_xg
      ADD CONSTRAINT xgmind_public_archive_match_xg_source_git_blob_sha_format
      CHECK (source_git_blob_sha IS NULL OR source_git_blob_sha ~ '^[0-9a-f]{40}$');
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'xgmind_public_archive_match_xg_source_git_commit_sha_format'
      AND conrelid = 'public.xgmind_public_archive_match_xg'::regclass
  ) THEN
    ALTER TABLE public.xgmind_public_archive_match_xg
      ADD CONSTRAINT xgmind_public_archive_match_xg_source_git_commit_sha_format
      CHECK (source_git_commit_sha IS NULL OR source_git_commit_sha ~ '^[0-9a-f]{40}$');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS public.xgmind_public_archive_source_snapshot_manifest (
  provider text NOT NULL DEFAULT 'xgmind_public_archive'
    CHECK (provider = 'xgmind_public_archive'),
  source_snapshot_sha256 text NOT NULL
    CHECK (source_snapshot_sha256 ~ '^[0-9a-f]{64}$'),
  source_git_blob_sha text NOT NULL
    CHECK (source_git_blob_sha ~ '^[0-9a-f]{40}$'),
  source_git_commit_sha text NOT NULL
    CHECK (source_git_commit_sha ~ '^[0-9a-f]{40}$'),
  source_updated_at timestamptz NOT NULL,
  source_url text NOT NULL,
  license text NOT NULL DEFAULT 'CC-BY-4.0'
    CHECK (license = 'CC-BY-4.0'),
  attribution text NOT NULL DEFAULT 'XG Mind'
    CHECK (attribution = 'XG Mind'),
  recorded_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT xgmind_public_archive_source_snapshot_manifest_pk
    PRIMARY KEY (provider, source_snapshot_sha256)
);

ALTER TABLE public.xgmind_public_archive_source_snapshot_manifest
  ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.xgmind_public_archive_source_snapshot_manifest
  FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE public.xgmind_public_archive_source_snapshot_manifest
  TO service_role;

CREATE TRIGGER xgmind_public_archive_source_snapshot_manifest_immutable
  BEFORE UPDATE OR DELETE
  ON public.xgmind_public_archive_source_snapshot_manifest
  FOR EACH ROW
  EXECUTE FUNCTION public.prevent_xgmind_archive_snapshot_mutation();

COMMENT ON TABLE public.xgmind_public_archive_source_snapshot_manifest IS
  'Append-only mapping from XGMind source file SHA-256 snapshots to verified Git commit/blob provenance. Match snapshots remain immutable; this manifest closes the source-version hash gap.';
COMMENT ON COLUMN public.xgmind_public_archive_match_xg.source_git_commit_sha IS
  'Verified Git commit containing the source file content identified by source_snapshot_sha256.';
