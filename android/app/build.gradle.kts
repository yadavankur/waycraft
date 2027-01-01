plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Release signing comes from environment variables (GitHub secrets in CI) when set.
// Otherwise builds use the shared dev key in this folder, so each build installs over the last.
// The dev key is public: fine for personal sideloading, not for publishing.
val ksFile = System.getenv("KEYSTORE_FILE")

// The "Build with A·I" page is this repo's GitHub Pages site. CI knows the repo, so the address is never written in the code.
val docsUrl = System.getenv("GITHUB_REPOSITORY")?.split("/")?.takeIf { it.size == 2 }
    ?.let { (owner, repo) -> "https://${owner.lowercase()}.github.io/$repo/" } ?: ""

android {
    namespace = "app.waycraft"
    compileSdk = 35

    defaultConfig {
        applicationId = "app.waycraft"
        minSdk = 26
        targetSdk = 35
        versionCode = (System.getenv("GITHUB_RUN_NUMBER") ?: "1").toInt()
        versionName = "1.0." + (System.getenv("GITHUB_RUN_NUMBER") ?: "0")
        buildConfigField("String", "DOCS_URL", "\"$docsUrl\"")
    }

    signingConfigs {
        create("dev") {
            storeFile = file("dev.keystore")
            storePassword = "waycraft-dev"
            keyAlias = "dev"
            keyPassword = "waycraft-dev"
        }
        if (ksFile != null && file(ksFile).exists()) {
            create("release") {
                storeFile = file(ksFile)
                storePassword = System.getenv("KEYSTORE_PASSWORD")
                keyAlias = System.getenv("KEY_ALIAS")
                keyPassword = System.getenv("KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release") ?: signingConfigs.getByName("dev")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
}

dependencies {
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.webkit:webkit:1.12.1")
}
