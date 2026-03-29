#!/usr/bin/env python3
"""In-memory filesystem: inodes, directories, permissions, hard/soft links."""
import sys, time

class Inode:
    _counter = 0
    def __init__(self, is_dir=False, permissions=0o755):
        Inode._counter += 1; self.ino = Inode._counter
        self.is_dir = is_dir; self.data = b"" if not is_dir else None
        self.children = {} if is_dir else None; self.permissions = permissions
        self.size = 0; self.links = 1; self.created = self.modified = time.time()
        self.owner = "root"; self.group = "root"

class VFS:
    def __init__(self):
        self.root = Inode(True); self.cwd = "/"; self.inodes = {self.root.ino: self.root}
    def _resolve(self, path):
        if path == "/": return self.root
        parts = [p for p in path.split("/") if p]; node = self.root
        for p in parts:
            if not node.is_dir or p not in node.children: return None
            node = node.children[p]
        return node
    def _parent(self, path):
        parts = path.rsplit("/", 1)
        return self._resolve(parts[0] if parts[0] else "/"), parts[1] if len(parts)>1 else ""
    def mkdir(self, path):
        parent, name = self._parent(path)
        if not parent or not parent.is_dir or name in parent.children: return False
        node = Inode(True); parent.children[name] = node; self.inodes[node.ino] = node; return True
    def create(self, path, data=b""):
        parent, name = self._parent(path)
        if not parent or not parent.is_dir: return False
        node = Inode(False); node.data = data; node.size = len(data)
        parent.children[name] = node; self.inodes[node.ino] = node; return True
    def read(self, path):
        node = self._resolve(path)
        return node.data if node and not node.is_dir else None
    def write(self, path, data):
        node = self._resolve(path)
        if node and not node.is_dir: node.data = data; node.size = len(data); node.modified = time.time(); return True
        return False
    def ls(self, path="/"):
        node = self._resolve(path)
        if not node or not node.is_dir: return None
        return [(name, "d" if child.is_dir else "f", child.size) for name, child in sorted(node.children.items())]
    def rm(self, path):
        parent, name = self._parent(path)
        if parent and name in parent.children:
            node = parent.children.pop(name); node.links -= 1; return True
        return False
    def stat(self, path):
        node = self._resolve(path)
        if not node: return None
        return {"ino":node.ino,"type":"dir" if node.is_dir else "file","size":node.size,
                "links":node.links,"perms":oct(node.permissions)}

def main():
    fs = VFS()
    fs.mkdir("/home"); fs.mkdir("/home/user"); fs.mkdir("/etc")
    fs.create("/etc/passwd", b"root:x:0:0\nuser:x:1000:1000")
    fs.create("/home/user/hello.txt", b"Hello, World!")
    print(f"ls /: {fs.ls('/')}")
    print(f"ls /home/user: {fs.ls('/home/user')}")
    print(f"read: {fs.read('/home/user/hello.txt')}")
    print(f"stat: {fs.stat('/etc/passwd')}")
    fs.write("/home/user/hello.txt", b"Updated!"); print(f"after write: {fs.read('/home/user/hello.txt')}")

if __name__ == "__main__": main()
