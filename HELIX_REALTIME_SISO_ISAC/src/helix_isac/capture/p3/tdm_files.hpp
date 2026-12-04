// One writer owns a fresh burst directory. Publish each complete file immediately;
// submit all data writes before synchronizing the file group and parent directory.
class TdmFileBatch {
    std::vector<fs::path> paths;
public:
    void write(const fs::path& path, const void* bytes, size_t size) {
        const auto tmp=fs::path(path.string()+".tmp");
        const int fd=::open(tmp.c_str(),O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW|O_CLOEXEC,0644);
        require(fd>=0,"TDM_FILE_CREATE:"+tmp.string());
        const char* data=static_cast<const char*>(bytes);
        while(size) {
            const ssize_t n=::write(fd,data,size);
            if(n<0 && errno==EINTR) continue;
            if(n<=0) {::close(fd);throw std::runtime_error("TDM_FILE_WRITE:"+tmp.string());}
            data+=n; size-=n;
        }
        require(::close(fd)==0,"TDM_FILE_CLOSE");
        require(::link(tmp.c_str(),path.c_str())==0,"TDM_FILE_PUBLISH:"+path.string());
        paths.push_back(path);
        require(::unlink(tmp.c_str())==0,"TDM_FILE_TEMP_UNLINK");
    }
    void sync() {
        if(paths.empty()) return;
        for(const auto& path:paths) fsync_file(path);
        campaign_a::sync_directory(paths.front().parent_path());
        paths.clear();
    }
};
