import {createHash} from "node:crypto";

// Experimental acceleration of just two pure, private/package String accessors
// on the pinned Corretto 21 image. Read the real Java fields, including the
// JVM-configurable static flag. No string conversion or public indexing shortcut.
export const STRING_CODER_PIN=Object.freeze({
  ristretto:"bbdaa31e1c0761cb10c019d67e80d3484429f4e0",
  sourceSha256:"4aa5893752e1bba8e5de6ecdbc996b3531edf19199ea8dfaa930575ba7798369",
  jdk:"21.0.12.12.1",
  jdkSha256:"8785082c2fb999c024c8821e4a7c5391bda28f1667cceadafd78e2965b7669d2",
  jdkSource:"924f732108b4a03fdc1e99d7cd777587bcd8a278",
});
export function patchStringCoderIntrinsics(source){
  if(createHash("sha256").update(source).digest("hex")!==STRING_CODER_PIN.sourceSha256)throw Error("String coder intrinsic source pin changed");
  const anchor="use ristretto_classfile::VersionSpecification::Any;";
  const beforeTest="#[cfg(test)]\nmod tests {";
  if(source.split(anchor).length!==2||source.split(beforeTest).length!==2)throw Error("String coder intrinsic patch anchor changed");
  return source.replace(anchor,"use ristretto_classfile::{JAVA_21, VersionSpecification::{Any, Equal}};")
    .replace(beforeTest,`// Exact Corretto 21 String.isLatin1 and String.coder accessors.
// The original methods short-circuit when COMPACT_STRINGS is false.
// The same Java heap/static storage is read; LATIN1=0 and UTF16=1.
#[intrinsic_method("java/lang/String.isLatin1()Z", Equal(JAVA_21))]
pub fn bountyforge_is_latin1<T: Thread + 'static>(
    _thread: Arc<T>,
    mut parameters: Parameters,
) -> Result<Option<Value>> {
    let value = parameters.pop()?;
    let object = value.as_object_ref()?;
    let compact = object.class().static_value("COMPACT_STRINGS")?.as_i32()? != 0;
    let latin1 = compact && object.value("coder")?.as_i32()? == 0;
    Ok(Some(Value::from(latin1)))
}

#[intrinsic_method("java/lang/String.coder()B", Equal(JAVA_21))]
pub fn bountyforge_coder<T: Thread + 'static>(
    _thread: Arc<T>,
    mut parameters: Parameters,
) -> Result<Option<Value>> {
    let value = parameters.pop()?;
    let object = value.as_object_ref()?;
    let compact = object.class().static_value("COMPACT_STRINGS")?.as_i32()? != 0;
    let coder = if compact { object.value("coder")?.as_i32()? } else { 1 };
    Ok(Some(Value::Int(coder)))
}

${beforeTest}`);
}
export function assertStringCoderJdk(jdks){
  const entry=Array.isArray(jdks)?jdks.find(j=>j.major===21):undefined;
  if(entry?.version!==STRING_CODER_PIN.jdk||entry.sha256!==STRING_CODER_PIN.jdkSha256)throw Error("String coder intrinsic JDK pin changed");
}
