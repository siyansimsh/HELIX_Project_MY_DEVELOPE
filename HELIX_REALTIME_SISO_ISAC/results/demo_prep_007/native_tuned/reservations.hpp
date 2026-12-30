// One durable append per admission. Legacy USAGE.json is the dashboard projection.
void stage_text(const fs::path& path, const std::string& bytes) {
    int fd=::open(path.c_str(),O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC|O_NOFOLLOW,0644);
    require(fd>=0,"STAGE_EXCLUSIVE_OPEN "+path.string());
    size_t pos=0;
    while(pos<bytes.size()) {
        auto n=::write(fd,bytes.data()+pos,bytes.size()-pos);
        if(n<0 && errno==EINTR) continue;
        if(n<=0) { ::close(fd); throw std::runtime_error("STAGE_WRITE "+path.string()); }
        pos+=static_cast<size_t>(n);
    }
    require(::close(fd)==0,"STAGE_CLOSE "+path.string());
}

class Reservations {
    int fd;
public:
    explicit Reservations(const Session& s):fd(::open((s.run/"RF_RESERVATIONS.tsv").c_str(),
                O_CREAT|O_EXCL|O_APPEND|O_WRONLY|O_NOFOLLOW|O_CLOEXEC,0644)) {
        require(fd>=0,"RESERVATION_CREATE");
        try {
            campaign_a::write_all(fd,"burst\trole\tcopies\tsenses\tcomms\tgrids\trun_id\tconfig_sha256\tjob_sha256\twave_sha256\tdeadline_ns\n");
            campaign_a::sync_directory(s.run);
        } catch(...) { ::close(fd); throw; }
    }
    ~Reservations() { ::close(fd); }
    void charge(Session& s,unsigned i,const std::string& role,const Json& job_pin,const Json& wave) {
        std::ostringstream row;
        row<<i<<'\t'<<role<<'\t'<<s.copies<<'\t'<<s.senses<<'\t'<<s.comms<<'\t'<<s.rf_grids
           <<'\t'<<s.run_id<<'\t'<<s.config_sha<<'\t'<<job_pin.get<std::string>("sha256")
           <<'\t'<<wave.get<std::string>("sha256")<<'\t'<<s.deadline<<'\n';
        campaign_a::write_all(fd,row.str()); // loops short writes and fsyncs before returning
        const auto tmp=s.run/"USAGE.tmp";
        stage_text(tmp,campaign_a::json_text(tdm_usage(s,false)));
        fs::rename(tmp,s.run/"USAGE.json");
    }
};

unsigned prepare_directories(const Session& s,unsigned first) {
    const unsigned end=std::min({first+31,s.sense_max+s.comm_max,s.max_grids/2});
    for(unsigned n=first;n<=end;++n) {
        const auto dir=s.root/("Burst_"+std::to_string(n));
        require(fs::create_directory(dir) && fs::create_directory(dir/"raw") &&
                fs::create_directory(dir/"transport"),"TDM_FRESH_DIRECTORY");
    }
    campaign_a::sync_directory(s.root);
    return end;
}

// On an unfinished COMM keep evidence without advertising a decoded product.
void sync_unpublished_capture(const fs::path& dir) {
    if(dir.empty() || fs::exists(dir/"BURST.json")) return;
    for(const auto& path:{dir/"raw/iq.bin",dir/"Grid.index.json",dir/"CAPTURE.ready.json"})
        if(fs::exists(path)) fsync_file(path);
    campaign_a::sync_directory(dir/"raw");
    campaign_a::sync_directory(dir);
}
