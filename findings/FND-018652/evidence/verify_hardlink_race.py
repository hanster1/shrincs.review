#!/usr/bin/env python3
"""Clean-room Unix model of rue-shrincs FileCounterStore::persist hard-link race."""
import os
import shutil
import stat
import tempfile

MAGIC = "shrincs-counter-v1"
PK_HEX = "aa" * 48


def encode(pk_hex: str, nxt: int) -> bytes:
    return f"{MAGIC}\n{pk_hex}\n{nxt}\n".encode("ascii")


def decode(raw: bytes) -> tuple[str, int]:
    text = raw.decode("ascii")
    assert text.endswith("\n")
    lines = text.splitlines()
    assert len(lines) == 3 and lines[0] == MAGIC
    return lines[1], int(lines[2])


def file_id(st: os.stat_result) -> tuple[int, int]:
    return (st.st_dev, st.st_ino)


def check_store_file(path: str, expected_id: tuple[int, int]) -> None:
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise RuntimeError("StoreSymlink")
    if not stat.S_ISREG(st.st_mode) or file_id(st) != expected_id:
        raise RuntimeError("StoreReplaced")
    if st.st_nlink != 1:
        raise RuntimeError(f"StoreHardLinked(nlink={st.st_nlink})")


def open_store(path: str) -> tuple[tuple[int, int], int, int]:
    st = os.lstat(path)
    assert not stat.S_ISLNK(st.st_mode) and stat.S_ISREG(st.st_mode)
    fd = os.open(path, os.O_RDONLY)
    try:
        sid = file_id(os.fstat(fd))
        check_store_file(path, sid)
        with os.fdopen(os.dup(fd), "rb") as f:
            pk, nxt = decode(f.read())
        assert pk == PK_HEX
        return sid, nxt, fd
    except Exception:
        os.close(fd)
        raise


def run_test() -> None:
    base = tempfile.mkdtemp(prefix="hl_race_")
    try:
        store_dir = os.path.join(base, "store")
        backup_dir = os.path.join(base, "backup")
        os.makedirs(store_dir)
        os.makedirs(backup_dir)
        store_path = os.path.join(store_dir, "key.counter")
        tmp_path = store_path + ".tmp"
        dir_fd = os.open(store_dir, os.O_RDONLY)

        # Create initial store at next = 0 (mirrors create_starting_at L126-136)
        fd = os.open(store_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        os.write(fd, encode(PK_HEX, 0))
        os.fsync(fd)
        store_id = file_id(os.fstat(fd))
        os.close(fd)
        os.fsync(dir_fd)

        # Case 1 (control): hard link created before check_unchanged()
        bk_pre = os.path.join(backup_dir, "pre.counter")
        os.link(store_path, bk_pre)
        try:
            check_store_file(store_path, store_id)
            print("CASE1_PRE_CHECK: UNEXPECTED PASS")
        except RuntimeError as exc:
            print(f"CASE1_PRE_CHECK: CAUGHT ({exc})")
        os.unlink(bk_pre)

        # Case 2 (current persist sequence): hard link created during fsync(.tmp) (L205..L222)
        check_store_file(store_path, store_id)  # L205 passes (nlink == 1)
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)                 # L209
        tfd = os.open(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)  # L214-217
        os.write(tfd, encode(PK_HEX, 1))        # L218
        os.fsync(tfd)                           # L219 (disk flush)

        # Concurrent hard link lands in the L205..L222 window:
        bk_race = os.path.join(backup_dir, "snap0.counter")
        os.link(store_path, bk_race)
        nlink_before_rename = os.lstat(store_path).st_nlink

        new_id = file_id(os.fstat(tfd))         # L220
        os.close(tfd)                           # L221
        os.rename(tmp_path, store_path)         # L222
        store_id = new_id                       # L223
        os.fsync(dir_fd)                        # L224

        st_live = os.lstat(store_path)
        st_bk = os.lstat(bk_race)
        print(
            f"CASE2_CURRENT_RACE: nlink_before_rename={nlink_before_rename} | "
            f"after_rename live_nlink={st_live.st_nlink} backup_nlink={st_bk.st_nlink} "
            f"same_ino={st_live.st_ino == st_bk.st_ino}"
        )

        # Subsequent reserve check on live store sees nlink == 1 and passes silently:
        check_store_file(store_path, store_id)
        print("CASE2_CURRENT_RACE: subsequent check_store_file(live) PASSED")

        # Opening the surviving hard link passes open() cleanly with stale next = 0:
        _, bk_next, bk_fd = open_store(bk_race)
        os.close(bk_fd)
        print(f"CASE2_CURRENT_RACE: open_store(backup) PASSED with stale next={bk_next}")

        # Case 3 (fixed persist): hold open handle to old file across rename, check nlink == 0
        cur_sid, cur_next, old_fd = open_store(store_path)
        check_store_file(store_path, cur_sid)
        tfd = os.open(tmp_path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o644)
        os.write(tfd, encode(PK_HEX, cur_next + 1))
        os.fsync(tfd)
        check_store_file(store_path, cur_sid)

        # Concurrent hard link lands right before rename():
        bk_race2 = os.path.join(backup_dir, "snap1.counter")
        os.link(store_path, bk_race2)

        os.rename(tmp_path, store_path)
        os.fsync(dir_fd)
        old_nlink_after = os.fstat(old_fd).st_nlink
        os.close(old_fd)
        os.close(tfd)
        print(
            f"CASE3_FIXED_RACE: post_rename old_handle_nlink={old_nlink_after} -> "
            f"{'CAUGHT (StoreHardLinked; counter burned, not returned)' if old_nlink_after != 0 else 'MISSED'}"
        )

        # Case 4 (fixed persist, clean control): no hard link created before rename()
        cur_sid4, cur_next4, old_fd4 = open_store(store_path)
        tfd = os.open(tmp_path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o644)
        os.write(tfd, encode(PK_HEX, cur_next4 + 1))
        os.fsync(tfd)
        new_id4 = file_id(os.fstat(tfd))
        check_store_file(store_path, cur_sid4)
        os.rename(tmp_path, store_path)
        os.fsync(dir_fd)
        old_nlink_clean = os.fstat(old_fd4).st_nlink
        os.close(old_fd4)
        print(
            f"CASE4_FIXED_CLEAN: post_rename old_handle_nlink={old_nlink_clean} -> "
            f"{'OK (counter returned)' if old_nlink_clean == 0 else 'UNEXPECTED ERROR'}"
        )

        # Case 5 (fixed persist, link after rename): old_handle sees 0, next reserve catches new link
        bk_after = os.path.join(backup_dir, "after_rename.counter")
        os.link(store_path, bk_after)
        try:
            check_store_file(store_path, new_id4)
            print("CASE5_POST_RENAME_LINK: UNEXPECTED PASS")
        except RuntimeError as exc:
            print(f"CASE5_POST_RENAME_LINK: CAUGHT on next reserve ({exc})")
        os.close(tfd)
        os.close(dir_fd)
    finally:
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    run_test()
