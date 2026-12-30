static bool qualified_image(const std::string& name, const std::string& sha) {
    if (name == "P31" && sha == "41b34a93bce5edd433c085d367941c85281ee94ecb96266bc422f224b48ce2fc") return true;
    if (name == "P3P" && sha == "2d278e68ba8a82dd01f54ae84b0ceb178e89efa79e43052d7a128e61ddae0294") return true;
    if (name == "P3PD" && sha == "43c559a71a3a42265d541d643cf0f09a5d3095b56a827966e3e292b7fbc2dea4") return true;
    if (name == "P3PDU" && sha == "4b759bd182f5724ed9f1c83a04c1d7bb5f5cb8db5f5da38c2141e8f6894ec959") return true;
    if (name == "P3PDUA" && sha == "af817d3bc61ef75b37d3619ee2a5a03fe25e57a03d37dee6b33bc57b272ef4cb") return true;
    if (name == "P3PDUA_A2" && sha == "9a90142c7508421fd3fbf2b5a42f2da285143cf96422ce1e0c4b382a0fdd9334") return true;
    return false;
}
